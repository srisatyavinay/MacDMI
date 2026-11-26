# MacDMI-mini (CSE 585)

A miniature **Declarative Model Interface for macOS**: the LLM declares *which control, what state, what to observe*;
deterministic code navigates the menus/dialogs through the Accessibility API, verifies, and reports structured errors.
Full plan and extension points: [docs/PLAN.md](docs/PLAN.md).

```
macOS app --AX--> extract (stable ids) --> crawler (menus + dialogs, safety denylist) --> graph.json
graph.json --> forest.json (one path per control) --> resolver --> dmi (access / set_state / observe)
tools.py: S1 imp | S2 forest | S3 dmi  --> server.py (MCP stdio)  and  eval/ (agent loop, tasks, report)
```

## Setup
```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest            # unit tests run against an in-memory fake UI (no permissions needed)
```
Live use needs **System Settings > Privacy & Security > Accessibility** enabled for your terminal/IDE.

## Build the navigation models (RQ1)
```bash
.venv/bin/python -m macdmi.crawler --app com.apple.TextEdit  --out models/textedit --keys cmd+n
.venv/bin/python -m macdmi.crawler --app com.apple.calculator --out models/calculator
```
The crawler never presses controls matching `safety.py` (Save, Quit, Close, Open, ...); they are listed as `skipped` in `graph.json`.
Close important TextEdit documents first.

## Serve over MCP
```bash
.venv/bin/python -m macdmi.server --app com.apple.TextEdit --mode dmi --model-dir models/textedit
# --mode imp (S1: get_tree/click/type_text/press_key) | forest (S2: S1 + navigation outline) | dmi (S3: get_model/declare)
```

## Evaluate (RQ2, RQ3)
```bash
export ANTHROPIC_API_KEY=...
.venv/bin/python -m eval.run_eval --systems s1 s2 s3 --repeats 3 --model claude-sonnet-5-5
.venv/bin/python eval/report.py results/run.jsonl
```
Tasks live in `eval/tasks/*.yaml`; success is checked from real app state (`eval/checks.py`), not the agent's claim.

## Status
Verified live on macOS (TextEdit, Calculator): extraction with stable IDs, crawler, forest, resolver, and the declarative
`access` / `set_state` / `observe` including the Settings-window path, plus the automatic success checks.
The MCP server was verified over a real MCP client (needs `mcp<2`). All 8 tasks x S1/S2/S3 were run once with a coding
agent standing in for the LLM (24/24 succeeded; S3 needs the fewest tool calls): see [docs/RESULTS.md](docs/RESULTS.md),
which also lists the proposal checklist and what is still missing.
Not yet run: the LLM eval through the API (needs `ANTHROPIC_API_KEY`; gives tokens, latency, 3 repeats).
`python -m eval.agent_cli begin|call|end` drives one run by hand without a key.
See [docs/RUNNING.md](docs/RUNNING.md) and `.claude/skills/run-macdmi/SKILL.md`.
