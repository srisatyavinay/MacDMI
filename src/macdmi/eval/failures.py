"""RQ3 failure analysis (paper §5.6): an LLM judge proposes a policy/mechanism label for every failed
run from its execution log and the agent's reasoning; a person confirms or corrects each label in
results/<sweep>/failure_labels.csv (columns human_category / human_subcategory / labeller).

    python -m macdmi.eval.failures <sweep>          # judge model: GPT-6 Luna (cheap); costs go to the sweep budget
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from dotenv import load_dotenv

from ..agent.llm import Budget, ModelSetting, OpenRouterLLM
from .runner import BUDGET_STOP
from .tasks import ROOT_DIR, load_tasks

SUBCATEGORIES = {
    "policy": ["ambiguous_task", "control_semantics", "visual_semantic", "task_semantics", "topology_inaccuracy"],
    "mechanism": ["localization_navigation", "composite_interaction", "ax_limitation"],
}
JUDGE_SYSTEM = """You classify why a computer-use agent failed a task in a macOS app (paper: DMI, EuroSys '26).
- policy-level: the agent chose the wrong thing to do.
  ambiguous_task: the task description admits another reasonable reading;
  control_semantics: it misread what a control does (e.g. a control applies to a different scope than assumed);
  visual_semantic: it misread the screenshot or the document's content;
  task_semantics: it misunderstood a detail of the task (wrong value, wrong target object, stopped early);
  topology_inaccuracy: the navigation topology was wrong or missing the needed control.
- mechanism-level: the agent knew what to do but could not carry it out.
  localization_navigation: it could not find or reach the control (wrong clicks, lost in menus/panels);
  composite_interaction: a multi-part interaction failed (text selection, dragging, color pickers, typing into fields);
  ax_limitation: the macOS accessibility API did not expose or perform what was needed.
Answer with JSON: {"category": "policy"|"mechanism", "subcategory": <one of the names above>, "rationale": <2-3 sentences citing the log>}."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["category", "subcategory", "rationale"],
          "properties": {"category": {"type": "string", "enum": list(SUBCATEGORIES)},
                         "subcategory": {"type": "string", "enum": [s for v in SUBCATEGORIES.values() for s in v]},
                         "rationale": {"type": "string"}}}
FIELDS = ["run_id", "task", "setting", "model_key", "end_status", "judge_category", "judge_subcategory",
          "judge_rationale", "human_category", "human_subcategory", "labeller", "notes"]


def run_log(sweep: Path, run: dict) -> str:
    calls = [json.loads(l) for l in (sweep / "calls.jsonl").read_text().splitlines()]
    actions = [json.loads(l) for l in (sweep / "actions.jsonl").read_text().splitlines()] if (sweep / "actions.jsonl").exists() else []
    lines = []
    for c in (c for c in calls if c["run_id"] == run["run_id"]):
        r = c.get("response") or {}
        lines.append(f"[{c['agent']} step {c['step']}] thought: {str(r.get('Thought', ''))[:500]}")
        if c["agent"] == "host":
            lines.append(f"   subtask: {r.get('CurrentSubtask', '')} | status: {r.get('Status')}")
        else:
            lines.append(f"   status: {r.get('Status')} | actions: {json.dumps(r.get('Actions', []), ensure_ascii=False)[:600]}")
            for a in (a for a in actions if a["run_id"] == run["run_id"] and a["step"] == c["step"]):
                res = a.get("error") or a.get("result")
                lines.append(f"   -> {a.get('function')} {'ok' if a.get('ok') else 'FAILED'}: {json.dumps(res, ensure_ascii=False)[:500]}")
    return "\n".join(lines)[-12000:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep")
    a = ap.parse_args()
    load_dotenv(ROOT_DIR / ".env")
    sweep = ROOT_DIR / "results" / a.sweep
    out = sweep / "failure_labels.csv"
    done = {r["run_id"] for r in csv.DictReader(out.open())} if out.exists() else set()
    _, tasks = load_tasks()
    prompts = {t["id"]: t["prompt"] for t in tasks}
    runs = [json.loads(l) for l in (sweep / "runs.jsonl").read_text().splitlines()]
    failed = [r for r in runs if not r.get("success") and r["run_id"] not in done]
    llm = OpenRouterLLM(ModelSetting("openai/gpt-6-luna", "medium"), Budget(sweep / "budget.json", BUDGET_STOP))
    new = not out.exists()
    with out.open("a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        for r in failed:
            row = {k: r.get(k, "") for k in ("run_id", "task", "setting", "model_key", "end_status")}
            if r.get("end_status") == "HARNESS_ERROR" or r.get("excluded"):  # not an agent failure: excluded from policy/mechanism
                row.update(judge_category="harness", judge_subcategory="harness_error", judge_rationale=r.get("harness_error", ""))
            else:
                user = (f"Task: {prompts.get(r['task'], r['task'])}\nInterface: {r['setting']} (s1 GUI-only, s2 GUI + forest "
                        f"knowledge, s3 GUI+DMI)\nEnd status: {r.get('end_status')}\nSuccess check (expected vs observed): "
                        f"{json.dumps(r.get('check'), ensure_ascii=False)}\n\nExecution log:\n{run_log(sweep, r)}")
                verdict, _ = llm(JUDGE_SYSTEM, user, [], SCHEMA, "failure_label")
                row.update(judge_category=verdict.get("category"), judge_subcategory=verdict.get("subcategory"),
                           judge_rationale=verdict.get("rationale"))
            w.writerow(row)
            f.flush()
            print(r["run_id"], row["judge_category"], row["judge_subcategory"])
    print(f"labels in {out}; fill human_category / human_subcategory / labeller to confirm")


if __name__ == "__main__":
    main()
