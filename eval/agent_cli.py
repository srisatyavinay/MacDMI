"""Drive one eval run by hand, one tool call per invocation (no API key needed).

A human or a coding agent plays the LLM. Setup, tools, success check and metrics are the same as
eval/run_eval.py; only the model loop is replaced.

    python -m eval.agent_cli begin s3 te_bold      # reset app state, print prompt + tool list
    python -m eval.agent_cli call get_model '{}'   # one tool call (logged)
    python -m eval.agent_cli end "DONE bolded it"  # automatic check, restore prefs, append to results
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))

from run_eval import SYSTEMS, load_tasks  # noqa: E402

STATE = ROOT / "results" / ".agent_state.json"
OUT = ROOT / "results" / "agent_run.jsonl"


def _app(task):
    from macdmi.ax import MacApp
    return MacApp(task["app"])


def _task(tid):
    return next(t for t in load_tasks([tid]))


def begin(system, tid):
    from envs import discard_scratch_docs, setup_step, textedit_new_doc_format
    from macdmi.ax import trusted
    from macdmi.tools import Toolset
    assert trusted(), "no Accessibility permission"
    task = _task(tid)
    app = _app(task)
    original = None
    if task["app"] == "com.apple.TextEdit":
        app.launch()
        discard_scratch_docs(app)
        original = textedit_new_doc_format(app, True)
    for step in task["setup"]:
        setup_step(app, step)
    mode = SYSTEMS[system]
    ts = Toolset(app, mode, ROOT / task["model_dir"] if mode != "imp" else None)
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps({"system": system, "task": tid, "t0": time.time(), "tool_calls": 0,
                                 "error_codes": [], "original_rich": original, "log": []}))
    print("TASK:", task["prompt"], "| APP:", task["name"], "| SYSTEM:", system, f"({mode})")
    for s in ts.specs():
        print("TOOL", s["name"], "-", s["description"], json.dumps(s["input_schema"]["properties"]))


def call(name, args):
    import re
    from macdmi.tools import Toolset
    st = json.loads(STATE.read_text())
    task = _task(st["task"])
    mode = SYSTEMS[st["system"]]
    ts = Toolset(_app(task), mode, ROOT / task["model_dir"] if mode != "imp" else None)
    out = ts.call(name, json.loads(args))
    st["tool_calls"] += 1
    st["error_codes"] += re.findall(r'"code":\s*"([A-Z_]+)"', out)
    if out.startswith("error:"):
        st["error_codes"].append("TOOL_ERROR")
    st["log"].append({"tool": name, "args": json.loads(args), "ok": not out.startswith("error:")})
    STATE.write_text(json.dumps(st))
    print(out)


def end(final_text):
    from checks import run_check
    from envs import textedit_new_doc_format
    st = json.loads(STATE.read_text())
    task = _task(st["task"])
    app = _app(task)
    app.wait(0.5)
    ok = bool(run_check(app, task["check"]))
    if st["original_rich"] is not None:
        textedit_new_doc_format(app, st["original_rich"])
    rec = {"system": st["system"], "task": st["task"], "tier": task["tier"], "rep": 0, "model": "claude-sonnet-5-5 (manual agent)",
           "success": ok, "tool_calls": st["tool_calls"], "llm_calls": st["tool_calls"] + 1, "error_codes": st["error_codes"],
           "finished": final_text.startswith("DONE") or final_text.startswith("FAILED"), "final_text": final_text,
           "wall_seconds": round(time.time() - st["t0"], 1), "log": st["log"]}
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    STATE.unlink()
    print("SUCCESS" if ok else "FAIL", "| tool_calls", st["tool_calls"], "| errors", st["error_codes"])


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"begin": begin, "call": call, "end": end}[cmd](*a)
