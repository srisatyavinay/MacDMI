"""Run a sweep: tasks x settings x models x repeats -> results/<sweep>/{env.json, runs.jsonl,
calls.jsonl, actions.jsonl, runs/<run_id>/step*.png, budget.json}. Resumable: finished run ids are
skipped. Stops before any call once the budget's stop is reached.

    python -m macdmi.eval.runner --plan smoke --sweep smoke1
    python -m macdmi.eval.runner --plan main --sweep main1
    python -m macdmi.eval.runner --plan pilot --sweep dry --dry-run   # scripted LLM, no API, $0
    python -m macdmi.eval.runner --plan s4smoke --sweep s4smoke1      # S1, S3, S4 side by side (small batch)
    python -m macdmi.eval.runner --plan numbers_ms --sweep numbers_ms1 --prompts v2   # multi-surface Numbers, S1 vs S4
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

from ..agent import agents, prompts
from ..agent.actions import SEARCH_K
from ..agent.agents import JsonlLog, RunContext, run_task
from ..agent.observation import AppQuit
from ..ax import input as inp
from ..ax.snapshot import snapshot
from ..agent.llm import Budget, BudgetExceeded, ModelSetting, OpenRouterLLM, ScriptedLLM, key_status
from ..model.build import load_config, serialize_config
from ..runtime.executor import Executor, Topology
from ..runtime.retrieve import EMBED_MODEL, HashEmbedder, OpenRouterEmbedder, Retriever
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
KEY_RESERVE = 0.5  # stop before a run when the key's own credit limit has less than this left
SMALL_TASKS = ["pages_bold_title", "pages_size_24", "pages_font_times", "numbers_currency", "numbers_freeze_ab",
               "numbers_sort_amount", "keynote_dissolve", "keynote_duplicate_last2"]  # Luna comparison (8 of 20)
# S4 smoke batch (2026-12-02): Terra on 8 tasks (3 per app minus one; incl. the retrieval stress cases numbers_popup and
# pages_blank_page), Luna on 4 of them; S1, S3 and S4 interleaved per task so all three see the same API conditions.
S4_TASKS = ["pages_bold_title", "pages_font_times", "pages_blank_page", "numbers_currency", "numbers_freeze_ab",
            "numbers_popup", "keynote_dissolve", "keynote_duplicate_last2"]
S4_LUNA = ["pages_bold_title", "numbers_currency", "numbers_freeze_ab", "keynote_duplicate_last2"]
# Multi-surface Numbers tasks (2026-12-02): 3-4 changes each on a pre-selected range, spread over inspector tabs,
# popups and menus, so GUI-only needs several navigate-observe rounds where DMI can declare all targets at once.
MULTI_TASKS = ["numbers_ms_price", "numbers_ms_header", "numbers_ms_layout", "numbers_ms_percent", "numbers_ms_units",
               "numbers_ms_mixed"]
# Final-round simple batch (user decision 2026-12-03): the 12 hand-written tasks, 4 per app, one per tier
SIMPLE_TASKS = ["pages_bold_title", "pages_font_courier", "pages_size_24", "pages_title_style", "numbers_bold_cell",
                "numbers_currency", "numbers_sort", "numbers_total", "keynote_new_slide", "keynote_dissolve",
                "keynote_widescreen", "keynote_title_style"]
# Second round (2026-12-02): the same design for Pages and Keynote; all 18 run in S1-S4 (plan `complex`)
COMPLEX_TASKS = [f"numbers_ms_{x}" for x in ("price", "headcols", "layout", "percent", "units", "mixed")] + [
    f"pages_ms_{x}" for x in ("title", "body", "note", "all", "heading", "mixed")] + [
    f"keynote_ms_{x}" for x in ("numbers", "layout", "textstyle", "show", "fade", "loop")]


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
    if plan == "s4smoke":
        return ([(t, s, "terra", 0) for t in S4_TASKS for s in ("s1", "s3", "s4")]
                + [(t, s, "luna", 0) for t in S4_LUNA for s in ("s1", "s3", "s4")])
    if plan in ("final_simple", "final_complex"):  # final round (2026-12-03): one design for both batches,
        # prompt v2, S1-S4 each with Terra x2 and Luna x2; blocks Terra r0, Luna r0, Terra r1, Luna r1, every
        # setting interleaved per task
        return [(t, s, m, r) for m, r in (("terra", 0), ("luna", 0), ("terra", 1), ("luna", 1)) for t in task_ids
                for s in ("s1", "s2", "s3", "s4")]
    if plan == "complex":  # blocks: Terra rep 0, Luna rep 0, Terra rep 1; every setting interleaved per task
        return [(t, s, m, r) for m, r in (("terra", 0), ("luna", 0), ("terra", 1)) for t in task_ids
                for s in ("s1", "s2", "s3", "s4")]
    if plan == "main_s4":  # S4 on the main1 tasks with main1's design (Terra x3, Luna on SMALL_TASKS)
        return ([(t, "s4", "terra", r) for r in range(3) for t in task_ids]
                + [(t, "s4", "luna", 0) for t in task_ids if t in SMALL_TASKS])
    if plan == "numbers_ms":
        return [(t, s, m, 0) for m in ("terra", "luna") for t in MULTI_TASKS for s in ("s1", "s3", "s4")]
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


def write_env(out: Path, plan: str, topo_root: Path, dry: bool, prompt_version: str) -> None:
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
        "prompt_version": prompt_version,
        "prompts_v2_sha": hashlib.sha256((prompts.APP_EXAMPLES + prompts.VISIT_RULES_UPSTREAM).encode()).hexdigest()[:16],
        "prompts_s4_sha": hashlib.sha256((prompts.SEARCH_API + prompts.RETRIEVED_KNOWLEDGE + prompts.S4_RULES)
                                         .encode()).hexdigest()[:16],
        "retrieval": {"embed_model": "hash" if dry else EMBED_MODEL, "provider": "openai", "mode": "hybrid (dense + BM25, RRF), per clause, round-robin merge",
                      "top_k": agents.TOP_K, "search_k": SEARCH_K},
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


def one_run(task, app_cfg, setting, model_key, rep, out: Path, topo_root: Path, budget: Budget, dry: bool,
            embedders: dict, prompt_version: str = "v1") -> dict:
    rid = run_id(task["id"], setting, model_key, rep)
    rec = {"run_id": rid, "task": task["id"], "app": task["app"], "tier": task["tier"], "setting": setting,
           "model": MODELS[model_key].model, "effort": MODELS[model_key].effort, "model_key": model_key, "rep": rep,
           "prompt_version": prompt_version, "started": time.time()}
    t0 = time.time()
    app = prepare(task, app_cfg, out / "diag")
    rec["setup_s"] = round(time.time() - t0, 2)
    cfg = load_config(task["app"])
    topo = None
    retriever = None
    if setting in ("s2", "s3", "s4"):
        topo = Topology.load(topo_root / task["app"] / cfg["version"], cfg["blocklist"])
    if setting == "s4":
        if "e" not in embedders:
            embedders["e"] = HashEmbedder() if dry else OpenRouterEmbedder(budget)
        retriever = Retriever(topo, embedders["e"])
        rec["retrieval_index"] = {"key": retriever.key, "controls": len(retriever.uids), **retriever.index_info}
    llm = dry_llm() if dry else OpenRouterLLM(MODELS[model_key], budget)
    run_dir = out / "runs" / rid
    ctx = RunContext(rid, app, cfg["name"], setting, llm, run_dir, JsonlLog(out / "calls.jsonl"),
                     JsonlLog(out / "actions.jsonl"),
                     topology_text=topo.core_text if topo and setting != "s4" else "",
                     entry_refs=json.dumps(topo.entry_refs) if topo else "",
                     executor=Executor(app, topo) if setting in ("s3", "s4") else None,
                     serialize_cfg=serialize_config(cfg), retriever=retriever,
                     retrievals=JsonlLog(out / "retrievals.jsonl"), prompt_version=prompt_version)
    rec.update(run_task(ctx, task["prompt"]))
    t0 = time.time()
    app.wait(0.5)
    rec["menus_closed_before_check"] = close_menus(app)
    check = run_checks(task["app"], task["check"])
    rec.update(success=check["success"], check=check["details"], check_s=round(time.time() - t0, 2))
    rec.update(sums(out / "calls.jsonl", rid))
    rec["cost"] = round(rec["cost"] + rec.get("retrieval_cost", 0.0), 6)  # embedding calls (S4) count towards the run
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
    ap.add_argument("--plan", required=True, choices=["smoke", "pilot", "main", "terra_none", "s4smoke", "numbers_ms",
                                                         "complex", "main_s4", "final_simple", "final_complex"])
    ap.add_argument("--sweep", required=True, help="results/<sweep>/")
    ap.add_argument("--tasks", nargs="*", help="restrict to these task ids")
    ap.add_argument("--settings", nargs="*", choices=["s1", "s2", "s3", "s4"], help="restrict to these settings")
    ap.add_argument("--models", nargs="*", choices=list(MODELS), help="restrict to these models")
    ap.add_argument("--reps", nargs="*", type=int, help="restrict to these repeats")
    ap.add_argument("--reuse", nargs="*", default=[], help="sweeps whose finished runs (same prompts) count as done")
    ap.add_argument("--dry-run", action="store_true", help="scripted LLM: no API calls, no cost")
    ap.add_argument("--max-key-usage", type=float, help="stop before a run once the key's total usage would pass this ($)")
    ap.add_argument("--retry-harness", action="store_true", help="set HARNESS_ERROR runs aside and re-run them once")
    ap.add_argument("--prompts", choices=["v1", "v2"], default="v1", help="v2: upstream examples + visit rules")
    ap.add_argument("--topologies", default=str(ROOT_DIR / "topologies"))
    a = ap.parse_args()
    load_dotenv(ROOT_DIR / ".env")
    apps, tasks = load_tasks()
    by_id = {t["id"]: t for t in tasks}
    default = {"numbers_ms": MULTI_TASKS, "complex": COMPLEX_TASKS, "final_complex": COMPLEX_TASKS, "final_simple": SIMPLE_TASKS}.get(a.plan)
    ids = [t for t in (a.tasks or default or [t["id"] for t in tasks if not t.get("extra")])  # extra: not in main
           if not by_id[t].get("dropped")]
    out = ROOT_DIR / "results" / a.sweep
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "env.json").exists():
        write_env(out, a.plan, Path(a.topologies), a.dry_run, a.prompts)
    if json.loads((out / "env.json").read_text()).get("prompt_version", "v1") != a.prompts:
        raise SystemExit(f"sweep {a.sweep} was started with other prompts than --prompts {a.prompts}; use a new sweep")
    if a.retry_harness and (out / "runs.jsonl").exists():  # attempts kept as <rid>__harness1, excluded from results
        recs = [json.loads(l) for l in (out / "runs.jsonl").read_text().splitlines()]
        for r in recs:
            if r.get("end_status") == "HARNESS_ERROR" and not r.get("excluded"):
                r.update(run_id=set_aside(out, r["run_id"], "harness1"), excluded=True)
        (out / "runs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in recs))
    runs_log = JsonlLog(out / "runs.jsonl")
    done = {json.loads(l)["run_id"] for l in (out / "runs.jsonl").read_text().splitlines()} if (out / "runs.jsonl").exists() else set()
    for other in a.reuse:  # finished, non-excluded runs of an earlier sweep with the same prompts
        o = ROOT_DIR / "results" / other
        if json.loads((o / "env.json").read_text()).get("prompt_version", "v1") != a.prompts:
            raise SystemExit(f"--reuse {other}: other prompts than --prompts {a.prompts}")
        done |= {r["run_id"] for r in map(json.loads, (o / "runs.jsonl").read_text().splitlines()) if not r.get("excluded")}
    if a.reuse:  # recorded so the analysis can be pointed at both sweeps
        env_ = json.loads((out / "env.json").read_text())
        (out / "env.json").write_text(json.dumps({**env_, "reused_sweeps": sorted(set(env_.get("reused_sweeps", [])) | set(a.reuse))}, indent=1))
    budget = Budget(out / "budget.json", BUDGET_STOP)
    plan = [r for r in plan_runs(a.plan, ids, a.tasks) if r[0] in ids and (not a.settings or r[1] in a.settings)
            and (not a.models or r[2] in a.models) and (a.reps is None or r[3] in a.reps)]
    missing = sorted({by_id[t]["app"] for t, s, _, _ in plan if s != "s1"
                      and not (Path(a.topologies) / by_id[t]["app"] / "16.0" / "forest.json").exists()})
    if missing:
        raise SystemExit(f"no topology for {missing}: run `python -m macdmi.model.build <app>` first")
    if not a.dry_run:  # free check of the key before any app setup (OpenRouter /key; the key itself is never printed)
        k = key_status()
        if not k["ok"]:
            raise SystemExit(f"STOP: OpenRouter rejected the key: {k['error']}")
        print(f"key ok: limit {k.get('limit')}, used {k.get('usage')}, remaining {k.get('limit_remaining')}")
    embedders = {}  # one embedding client per sweep
    print(f"{len(plan)} runs planned, {sum(run_id(*r) in done for r in plan)} already done; spent ${budget.spent():.4f}")
    for task_id, setting, model_key, rep in plan:
        rid = run_id(task_id, setting, model_key, rep)
        if rid in done:
            continue
        task = by_id[task_id]
        if not a.dry_run and (k := key_status()).get("limit_remaining") is not None and k["limit_remaining"] < KEY_RESERVE:
            print(f"STOP: the OpenRouter key has ${k['limit_remaining']:.2f} left (< ${KEY_RESERVE}); raise its limit, then re-run")
            break
        if not a.dry_run and a.max_key_usage is not None and k.get("usage", 0) > a.max_key_usage - KEY_RESERVE:
            print(f"STOP: key usage ${k['usage']:.2f} is within ${KEY_RESERVE} of --max-key-usage ${a.max_key_usage:.2f}")
            break
        try:
            try:
                rec = one_run(task, apps[task["app"]], setting, model_key, rep, out, Path(a.topologies), budget, a.dry_run,
                              embedders, a.prompts)
            except AppQuit as e:  # something outside the harness quit the app: keep the attempt aside, retry once
                moved = set_aside(out, rid, "interrupted1")
                runs_log.write({"run_id": moved, "task": task_id, "app": task["app"], "setting": setting,
                                "model_key": model_key, "rep": rep, "success": False, "end_status": "APP_QUIT",
                                "excluded": True, "harness_error": str(e), **sums(out / "calls.jsonl", moved)})
                print(f"{rid}: app quit externally ({e}); attempt kept as {moved}, retrying once", flush=True)
                rec = one_run(task, apps[task["app"]], setting, model_key, rep, out, Path(a.topologies), budget, a.dry_run,
                              embedders, a.prompts)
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
