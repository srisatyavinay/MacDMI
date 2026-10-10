"""Tables for RQ1 (build), RQ2 (efficiency), RQ3 (failures).

    python eval/report.py results/run.jsonl
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"s1": "S1 AX-Imp", "s2": "S2 Forest", "s3": "S3 MacDMI"}


def classify(r: dict) -> str:
    """Failure taxonomy bucket for an unsuccessful run."""
    if r.get("harness_error"):
        return "harness-error"
    codes = r.get("error_codes", [])
    for c in ("DESTRUCTIVE_BLOCKED", "NOT_FOUND", "TIMEOUT", "NOT_ENABLED", "VERIFY_FAILED", "TOOL_ERROR"):
        if c in codes:
            return {"NOT_FOUND": "ambiguous-or-missing-control", "TIMEOUT": "timing",
                    "NOT_ENABLED": "precondition-missing", "VERIFY_FAILED": "verification-mismatch",
                    "TOOL_ERROR": "tool-error", "DESTRUCTIVE_BLOCKED": "destructive-blocked"}[c]
    if not r.get("finished"):
        return "step-limit"
    return "LLM-mistake"


def build_table():
    rows = []
    for g in sorted(ROOT.glob("models/*/graph.json")):
        m = json.loads(g.read_text())["meta"]
        rows.append(f"| {g.parent.name} | {m.get('menu_items')} | {m.get('window_controls')} | "
                    f"{len(m.get('skipped', []))} | {m.get('dialogs_explored')} | {m.get('seconds')} | {len(m.get('errors', []))} |")
    if not rows:
        return ""
    return ("## RQ1 - build\n| app | menu items | window controls | skipped (destructive) | dialogs explored | crawl s | errors |\n"
            "|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")


def main(path):
    runs = [json.loads(l) for l in open(path) if l.strip()]
    print(build_table())
    by = defaultdict(list)
    for r in runs:
        by[(r["task"], r["system"])].append(r)
    print("## RQ2 - efficiency (mean over repeats; success = automatic check)\n")
    print("| task | system | n | success | LLM calls | tokens in+out | LLM s |\n|---|---|---|---|---|---|---|")
    for (task, system), rs in sorted(by.items()):
        print(f"| {task} | {NAMES.get(system, system)} | {len(rs)} | {mean(r['success'] for r in rs):.0%} | "
              f"{mean(r.get('llm_calls', 0) for r in rs):.1f} | "
              f"{mean(r.get('input_tokens', 0) + r.get('output_tokens', 0) for r in rs):.0f} | "
              f"{mean(r.get('llm_seconds', 0) for r in rs):.1f} |")
    print("\n| system | n | success | LLM calls | tokens | LLM s |\n|---|---|---|---|---|---|")
    for system in sorted({r['system'] for r in runs}):
        rs = [r for r in runs if r["system"] == system]
        print(f"| {NAMES.get(system, system)} | {len(rs)} | {mean(r['success'] for r in rs):.0%} | "
              f"{mean(r.get('llm_calls', 0) for r in rs):.1f} | "
              f"{mean(r.get('input_tokens', 0) + r.get('output_tokens', 0) for r in rs):.0f} | "
              f"{mean(r.get('llm_seconds', 0) for r in rs):.1f} |")
    print("\n## RQ3 - failure taxonomy (failed runs)\n\n| system | bucket | count |\n|---|---|---|")
    c = Counter((r["system"], classify(r)) for r in runs if not r["success"])
    for (s, b), n in sorted(c.items()):
        print(f"| {NAMES.get(s, s)} | {b} | {n} |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "results" / "run.jsonl")
