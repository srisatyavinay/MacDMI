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

from dotenv import load_dotenv

from ..agent import prompts
from ..agent.agents import JsonlLog, RunContext, run_task
from ..agent.llm import Budget, BudgetExceeded, ModelSetting, OpenRouterLLM, ScriptedLLM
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
SMALL_TASKS = ["pages_bold_title", "pages_size_24", "numbers_currency", "numbers_sort", "keynote_new_slide",
               "keynote_dissolve"]  # 2 per app, for the small-model comparison


def plan_runs(plan: str, task_ids: list[str]) -> list[tuple[str, str, str, int]]:
    """(task, setting, model, rep) in execution order (grouped by task so each app warms once)."""
    if plan == "smoke":
        return [("pages_bold_title", "s3", "luna", 0), ("pages_bold_title", "s1", "luna", 0)]
    if plan == "pilot":
        return [("pages_bold_title", "s1", "terra", 0), ("pages_bold_title", "s3", "terra", 0),
                ("keynote_dissolve", "s1", "terra", 0), ("keynote_dissolve", "s3", "terra", 0),
                ("numbers_currency", "s1", "luna", 0), ("numbers_currency", "s3", "luna", 0)]
    if plan == "main":
        runs = []
        for t in task_ids:
            runs += [(t, s, "terra", r) for r in range(2) for s in ("s1", "s3")]
            runs.append((t, "s2", "terra", 0))
            if t in SMALL_TASKS:
                runs += [(t, s, "luna", 0) for s in ("s1", "s3")]
        return runs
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
    check = run_checks(task["app"], task["check"])
    rec.update(success=check["success"], check=check["details"], check_s=round(time.time() - t0, 2))
    rec.update(sums(out / "calls.jsonl", rid))
    rec["ended"] = time.time()
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, choices=["smoke", "pilot", "main", "terra_none"])
    ap.add_argument("--sweep", required=True, help="results/<sweep>/")
    ap.add_argument("--tasks", nargs="*", help="restrict to these task ids")
    ap.add_argument("--dry-run", action="store_true", help="scripted LLM: no API calls, no cost")
    ap.add_argument("--topologies", default=str(ROOT_DIR / "topologies"))
    a = ap.parse_args()
    load_dotenv(ROOT_DIR / ".env")
    apps, tasks = load_tasks()
    by_id = {t["id"]: t for t in tasks}
    ids = a.tasks or [t["id"] for t in tasks]
    out = ROOT_DIR / "results" / a.sweep
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "env.json").exists():
        write_env(out, a.plan, Path(a.topologies), a.dry_run)
    runs_log = JsonlLog(out / "runs.jsonl")
    done = {json.loads(l)["run_id"] for l in (out / "runs.jsonl").read_text().splitlines()} if (out / "runs.jsonl").exists() else set()
    budget = Budget(out / "budget.json", BUDGET_STOP)
    plan = [r for r in plan_runs(a.plan, ids) if r[0] in ids]
    missing = sorted({by_id[t]["app"] for t, s, _, _ in plan if s != "s1"
                      and not (Path(a.topologies) / by_id[t]["app"] / "16.0" / "forest.json").exists()})
    if missing:
        raise SystemExit(f"no topology for {missing}: run `python -m macdmi.model.build <app>` first")
    print(f"{len(plan)} runs planned, {sum(run_id(*r) in done for r in plan)} already done; spent ${budget.spent():.4f}")
    for task_id, setting, model_key, rep in plan:
        rid = run_id(task_id, setting, model_key, rep)
        if rid in done:
            continue
        task = by_id[task_id]
        try:
            rec = one_run(task, apps[task["app"]], setting, model_key, rep, out, Path(a.topologies), budget, a.dry_run)
        except BudgetExceeded as e:
            print(f"STOP: {e}")
            break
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
