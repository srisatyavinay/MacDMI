"""systems x tasks x repeats -> results/*.jsonl

    export ANTHROPIC_API_KEY=...
    python -m eval.run_eval --systems s1 s2 s3 --repeats 3 --model claude-sonnet-5-5
"""
from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))

SYSTEMS = {"s1": "imp", "s2": "forest", "s3": "dmi"}


def load_tasks(names=None):
    out = []
    for f in sorted((ROOT / "eval" / "tasks").glob("*.yaml")):
        cfg = yaml.safe_load(f.read_text())
        for t in cfg["tasks"]:
            if not names or t["id"] in names:
                out.append({**{k: cfg[k] for k in ("app", "name", "model_dir", "setup")}, **t})
    return out


def one_run(client, model, task, system, rep, temperature):
    from agent import run_agent
    from checks import run_check
    from envs import TEXTEDIT_PREFS, isolated_defaults, setup_step
    from macdmi.ax import MacApp
    from macdmi.tools import Toolset

    app = MacApp(task["app"])
    prefs = isolated_defaults("com.apple.TextEdit", TEXTEDIT_PREFS) if task["app"] == "com.apple.TextEdit" \
        else contextlib.nullcontext()
    rec = {"system": system, "task": task["id"], "tier": task["tier"], "rep": rep, "model": model, "ts": time.time()}
    with prefs:
        for step in task["setup"]:
            setup_step(app, step)
        mode = SYSTEMS[system]
        ts = Toolset(app, mode, ROOT / task["model_dir"] if mode != "imp" else None)
        rec.update(run_agent(client, model, ts, task["prompt"], task["name"], temperature=temperature))
        app.wait(0.5)
        rec["success"] = bool(run_check(app, task["check"]))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", nargs="+", default=["s1", "s2", "s3"], choices=list(SYSTEMS))
    ap.add_argument("--tasks", nargs="*", help="task ids (default: all)")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--out", default=str(ROOT / "results" / "run.jsonl"))
    a = ap.parse_args()

    from macdmi.ax import trusted
    if not trusted():
        raise SystemExit("Grant Accessibility permission to this terminal first.")
    import anthropic
    client = anthropic.Anthropic()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "a") as fh:
        for task in load_tasks(a.tasks):
            for system in a.systems:
                for rep in range(a.repeats):
                    try:
                        rec = one_run(client, a.model, task, system, rep, a.temperature)
                    except Exception as e:  # harness-level failure, kept as data
                        rec = {"system": system, "task": task["id"], "rep": rep, "success": False,
                               "harness_error": f"{type(e).__name__}: {e}", "error_codes": []}
                    fh.write(json.dumps(rec) + "\n"); fh.flush()
                    print(task["id"], system, rep, "OK" if rec["success"] else "FAIL",
                          rec.get("llm_calls"), flush=True)


if __name__ == "__main__":
    main()
