"""Run a sweep: tasks x settings x models x repeats -> results/<sweep>/{env.json, runs.jsonl,
calls.jsonl, actions.jsonl, runs/<run_id>/step*.png, budget.json}. Resumable: finished run ids are
skipped. Stops before any call once the budget's stop is reached.

    python -m macdmi.eval.runner --plan smoke --sweep smoke1
    python -m macdmi.eval.runner --plan main --sweep main1
    python -m macdmi.eval.runner --plan pilot --sweep dry --dry-run   # scripted LLM, no API, $0
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import time
import traceback
from pathlib import Path

import openai
from dotenv import load_dotenv

from ..agent import prompts
from ..agent.agents import JsonlLog, RunContext, run_task
from ..agent.observation import AppQuit
from ..ax import input as inp
from ..ax.snapshot import snapshot
from ..agent.llm import Budget, BudgetExceeded, ModelSetting, OpenRouterLLM, ScriptedLLM, key_status
from ..model.build import load_config, serialize_config
from ..runtime.executor import Executor, Topology
from .checks import run_checks
from .tasks import ROOT_DIR, load_tasks, prepare

MODELS = {
    "terra": ModelSetting("openai/gpt-6.1-terra", "medium"),
    "terra_none": ModelSetting("openai/gpt-6.1-terra", "none"),
    "luna": ModelSetting("openai/gpt-6-luna", "medium"),
}
# Standard-tier OpenAI prices on OpenRouter, $ per 1M tokens (input, cached input, output), 2026-11-30.
PRICES = {"openai/gpt-6.1-terra": (1.0, 0.05, 5.0), "openai/gpt-6-luna": (0.10, 0.01, 0.50)}
BUDGET_STOP = 27.0
SMALL_TASKS = ["pages_bold_title", "pages_size_24", "pages_font_times", "numbers_currency", "numbers_freeze_ab",
               "numbers_sort_amount", "keynote_dissolve", "keynote_duplicate_last2"]  # Luna comparison (8 of 20)


def plan_runs(plan: str, task_ids: list[str], chosen: list[str] | None = None) -> list[tuple[str, str, str, int]]:
    """(task, setting, model, rep) in execution order. `main` runs in priority blocks so a sweep cut short
    still holds complete comparisons: Terra S1+S3 rep 0, rep 1, Terra S2 (ablation), Luna S1+S3 on
    SMALL_TASKS, Terra S1+S3 rep 2 (the paper's third repeat, added after the pilot showed <1 min per run);
    within a block, runs are grouped by task so each app warms once."""
    if plan == "smoke":  # task(s) through every interface with the main model (default pages_bold_title)
        return [(t, s, "terra", 0) for t in (chosen or ["pages_bold_title"]) for s in ("s1", "s2", "s3")]
    if plan == "pilot":  # one new task per app end to end, both models
        return [("pages_blank_page", "s1", "terra", 0), ("pages_blank_page", "s3", "terra", 0),
                ("numbers_popup", "s1", "terra", 0), ("numbers_popup", "s3", "terra", 0),
                ("keynote_duplicate_last2", "s1", "luna", 0), ("keynote_duplicate_last2", "s3", "luna", 0)]
    if plan == "main":
        return ([(t, s, "terra", r) for r in range(2) for t in task_ids for s in ("s1", "s3")]
                + [(t, "s2", "terra", 0) for t in task_ids]
                + [(t, s, "luna", 0) for t in task_ids if t in SMALL_TASKS for s in ("s1", "s3")]
                + [(t, s, "terra", 2) for t in task_ids for s in ("s1", "s3")])
    if plan == "terra_none":
        return [(t, s, "terra_none", 0) for t in SMALL_TASKS for s in ("s1", "s3")]
    raise ValueError(f"unknown plan {plan!r}")


def run_id(task: str, setting: str, model: str, rep: int) -> str:
    return f"{task}__{setting}__{model}__r{rep}"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else "missing"


def app_version(bundle_app: str) -> str:
    plist = f"/Applications/{bundle_app} Creator Studio.app/Contents/Info"
    r = subprocess.run(["defaults", "read", plist, "CFBundleShortVersionString"], capture_output=True, text=True)
    return r.stdout.strip()


def write_env(out: Path, plan: str, topo_root: Path, dry: bool) -> None:
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=ROOT_DIR).stdout.strip()
    env = {
        "plan": plan, "dry_run": dry, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
        "git_commit": git("rev-parse", "HEAD"), "git_dirty": bool(git("status", "--porcelain")),
        "macos": platform.mac_ver()[0], "python": platform.python_version(),
        "apps": {a: app_version(a) for a in ("Pages", "Numbers", "Keynote")},
        "topologies": {a: {f: _sha(topo_root / a / "16.0" / f) for f in ("forest.json", "core.txt", "id_map.json")}
                       for a in ("pages", "numbers", "keynote")},
        "models": {k: vars(v) for k, v in MODELS.items()}, "prices_per_mtok": PRICES, "budget_stop": BUDGET_STOP,
        "prompts_sha": hashlib.sha256((prompts.APP_SYSTEM + prompts.HOST_SYSTEM + prompts.GUI_APIS +
                                       prompts.DMI_APIS + prompts.DMI_RULES).encode()).hexdigest()[:16],
        "task_file_sha": _sha(ROOT_DIR / "tasks" / "iwork.yaml"),
    }
    (out / "env.json").write_text(json.dumps(env, indent=1))


def dry_llm() -> ScriptedLLM:
    """Host assigns, AppAgent reports FINISH without acting, host confirms: exercises the pipeline."""
    host = {"Observation": "", "Thought": "dry run", "CurrentSubtask": "dry run", "Message": [], "Status": "ASSIGN"}
    app = {"Observation": "", "Thought": "dry run", "Actions": [], "Status": "FINISH", "Plan": "<FINISH>", "Comment": "dry run"}
    return ScriptedLLM([host, app, {**host, "Status": "FINISH"}])


def sums(calls_path: Path, rid: str) -> dict:
    keys = ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "cost", "latency_s")
    tot = {k: 0.0 for k in keys}
    n = 0
    if calls_path.exists():
        for line in calls_path.read_text().splitlines():
            c = json.loads(line)
            if c["run_id"] == rid:
                n += 1
                for k in keys:
                    tot[k] += c.get(k) or 0
    return {**{k: round(v, 6) for k, v in tot.items()}, "llm_calls": n}


def one_run(task, app_cfg, setting, model_key, rep, out: Path, topo_root: Path, budget: Budget, dry: bool) -> dict:
    rid = run_id(task["id"], setting, model_key, rep)
    rec = {"run_id": rid, "task": task["id"], "app": task["app"], "tier": task["tier"], "setting": setting,
           "model": MODELS[model_key].model, "effort": MODELS[model_key].effort, "model_key": model_key, "rep": rep,
           "started": time.time()}
    t0 = time.time()
    app = prepare(task, app_cfg, out / "diag")
    rec["setup_s"] = round(time.time() - t0, 2)
    cfg = load_config(task["app"])
    topo = None
    if setting in ("s2", "s3"):
        topo = Topology.load(topo_root / task["app"] / cfg["version"], cfg["blocklist"])
    llm = dry_llm() if dry else OpenRouterLLM(MODELS[model_key], budget)
    run_dir = out / "runs" / rid
    ctx = RunContext(rid, app, cfg["name"], setting, llm, run_dir, JsonlLog(out / "calls.jsonl"),
                     JsonlLog(out / "actions.jsonl"),
                     topology_text=topo.core_text if topo else "",
                     entry_refs=json.dumps(topo.entry_refs) if topo else "",
                     executor=Executor(app, topo) if setting == "s3" else None,
                     serialize_cfg=serialize_config(cfg))
    rec.update(run_task(ctx, task["prompt"]))
    t0 = time.time()
    app.wait(0.5)
    rec["menus_closed_before_check"] = close_menus(app)
    check = run_checks(task["app"], task["check"])
    rec.update(success=check["success"], check=check["details"], check_s=round(time.time() - t0, 2))
    rec.update(sums(out / "calls.jsonl", rid))
    rec["ended"] = time.time()
    return rec


def close_menus(app, tries: int = 3) -> int:
    """Escape any menu or popover the agent left open, which would block the AppleScript checker (an open
    menu changes nothing in the document; OSWorld's post-config likewise activates and saves the window
    before evaluating). Sheets stay: Escape would cancel their unapplied changes. Returns presses made."""
    n = 0
    while n < tries and app.is_running() and any(c.surface in ("menu", "popover") for c in snapshot(app.element())):
        inp.press_keys(app.pid, "escape")
        app.wait(0.5)
        n += 1
    return n


def set_aside(out: Path, rid: str, label: str) -> str:
    """Relabel an interrupted attempt (its call/action log lines and its run folder) as `<rid>__<label>`, so
    the retry starts clean and the attempt stays on record but out of the results."""
    new = f"{rid}__{label}"
    for name in ("calls.jsonl", "actions.jsonl"):
        p = out / name
        if p.exists():
            lines = [json.loads(l) for l in p.read_text().splitlines()]
            p.write_text("".join(json.dumps({**r, "run_id": new} if r.get("run_id") == rid else r,
                                            ensure_ascii=False, default=str) + "\n" for r in lines))
    if (out / "runs" / rid).exists():
        (out / "runs" / rid).rename(out / "runs" / new)
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, choices=["smoke", "pilot", "main", "terra_none"])
    ap.add_argument("--sweep", required=True, help="results/<sweep>/")
    ap.add_argument("--tasks", nargs="*", help="restrict to these task ids")
    ap.add_argument("--settings", nargs="*", choices=["s1", "s2", "s3"], help="restrict to these settings")
    ap.add_argument("--dry-run", action="store_true", help="scripted LLM: no API calls, no cost")
    ap.add_argument("--topologies", default=str(ROOT_DIR / "topologies"))
    a = ap.parse_args()
    load_dotenv(ROOT_DIR / ".env")
    apps, tasks = load_tasks()
    by_id = {t["id"]: t for t in tasks}
    ids = a.tasks or [t["id"] for t in tasks if not t.get("extra")]  # extra: smoke-only tasks
    out = ROOT_DIR / "results" / a.sweep
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "env.json").exists():
        write_env(out, a.plan, Path(a.topologies), a.dry_run)
    runs_log = JsonlLog(out / "runs.jsonl")
    done = {json.loads(l)["run_id"] for l in (out / "runs.jsonl").read_text().splitlines()} if (out / "runs.jsonl").exists() else set()
    budget = Budget(out / "budget.json", BUDGET_STOP)
    plan = [r for r in plan_runs(a.plan, ids, a.tasks) if r[0] in ids and (not a.settings or r[1] in a.settings)]
    missing = sorted({by_id[t]["app"] for t, s, _, _ in plan if s != "s1"
                      and not (Path(a.topologies) / by_id[t]["app"] / "16.0" / "forest.json").exists()})
    if missing:
        raise SystemExit(f"no topology for {missing}: run `python -m macdmi.model.build <app>` first")
    if not a.dry_run:  # free check of the key before any app setup (OpenRouter /key; the key itself is never printed)
        k = key_status()
        if not k["ok"]:
            raise SystemExit(f"STOP: OpenRouter rejected the key: {k['error']}")
        print(f"key ok: limit {k.get('limit')}, used {k.get('usage')}, remaining {k.get('limit_remaining')}")
    print(f"{len(plan)} runs planned, {sum(run_id(*r) in done for r in plan)} already done; spent ${budget.spent():.4f}")
    for task_id, setting, model_key, rep in plan:
        rid = run_id(task_id, setting, model_key, rep)
        if rid in done:
            continue
        task = by_id[task_id]
        try:
            try:
                rec = one_run(task, apps[task["app"]], setting, model_key, rep, out, Path(a.topologies), budget, a.dry_run)
            except AppQuit as e:  # something outside the harness quit the app: keep the attempt aside, retry once
                moved = set_aside(out, rid, "interrupted1")
                runs_log.write({"run_id": moved, "task": task_id, "app": task["app"], "setting": setting,
                                "model_key": model_key, "rep": rep, "success": False, "end_status": "APP_QUIT",
                                "excluded": True, "harness_error": str(e), **sums(out / "calls.jsonl", moved)})
                print(f"{rid}: app quit externally ({e}); attempt kept as {moved}, retrying once", flush=True)
                rec = one_run(task, apps[task["app"]], setting, model_key, rep, out, Path(a.topologies), budget, a.dry_run)
        except BudgetExceeded as e:
            print(f"STOP: {e}")
            break
        except (openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError) as e:
            print(f"STOP: the API refused the request ({type(e).__name__}: {e}); fix the key or model, then re-run")
            break  # nothing to record: no run happened
        except Exception as e:  # harness failure: kept as data, the sweep continues
            rec = {"run_id": rid, "task": task_id, "app": task["app"], "tier": task["tier"], "setting": setting,
                   "model_key": model_key, "rep": rep, "success": False, "end_status": "HARNESS_ERROR",
                   "harness_error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2000:],
                   **sums(out / "calls.jsonl", rid)}
        runs_log.write(rec)
        print(f"{rid:45s} {'OK  ' if rec['success'] else 'FAIL'} {rec.get('end_status')} steps={rec.get('steps')} "
              f"${rec.get('cost', 0):.4f} total=${budget.spent():.4f}", flush=True)


if __name__ == "__main__":
    main()
