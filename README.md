# MacDMI

A macOS port of the Declarative Model Interface (DMI) for LLM computer-use agents
(Wang, Li, Chen, *From Imperative to Declarative: Towards LLM-friendly OS Interfaces for
Boosted Computer-Use Agents*, EuroSys '26), built on macOS Accessibility (`AXUIElement`)
instead of Windows UI Automation, and evaluated on Pages, Numbers and Keynote.

An agent declares *which* control it wants (`visit`), *what state* to set, and *what to observe*. Deterministic
code navigates the app's menus, inspector tabs, popovers and sheets, acts, verifies, and reports structured errors.

| Part | Paper | Code |
|---|---|---|
| Control extraction with stable ids | §4.1 | `src/macdmi/ax/snapshot.py` |
| UI Navigation Graph by DFS differential capture, contexts, blocklist | §4.1 | `src/macdmi/model/crawl.py` |
| Path-unambiguous forest, cost-based externalization, core topology | §3.2–3.3 | `src/macdmi/model/{forest,prune,serialize}.py` |
| `visit` executor (reverse search, retries, fuzzy matching) | §3.4, §4.3 | `src/macdmi/runtime/{commands,executor}.py` |
| State / observation declarations | §3.5 | `src/macdmi/runtime/interfaces.py` |
| UFO2-style agent with GUI-only, GUI + forest and GUI+DMI settings | §5.1 | `src/macdmi/agent/` |
| Tasks, checkers, runner, failure analysis, report | §5 | `tasks/iwork.yaml`, `src/macdmi/eval/` |
| MCP server | proposal | `src/macdmi/server.py` |

Differences from the Windows implementation: [docs/OS_DIFFERENCES.md](docs/OS_DIFFERENCES.md).
Project history and decisions: [docs/PROJECT_LOG.md](docs/PROJECT_LOG.md).

## Setup

Requires macOS (tested on 27.2.1), Python 3.14, and Pages / Numbers / Keynote 16.0.

```bash
python3.14 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env   # then add OPENROUTER_API_KEY
.venv/bin/pytest       # no permissions needed
```

The app running MacDMI (your terminal) needs **Accessibility**, **Screen Recording** and **Automation**
permission in System Settings → Privacy & Security. Live commands take over the Mac while they run.

## Use

```bash
export PYTHONPATH=src
.venv/bin/python -m macdmi.model.build pages                         # crawl -> topologies/pages/16.0/
.venv/bin/python -m macdmi.server pages                              # MCP server over stdio
.venv/bin/python -m macdmi.eval.runner --plan smoke --sweep smoke1   # evaluation (see CLAUDE.md for all plans)
.venv/bin/python -m macdmi.eval.analysis smoke1                      # tables and figures
```
