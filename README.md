# MacDMI

A macOS port of the Declarative Model Interface (DMI) for LLM computer-use agents
(Wang, Li, Chen, *From Imperative to Declarative: Towards LLM-friendly OS Interfaces for
Boosted Computer-Use Agents*, EuroSys '26), built on macOS Accessibility (`AXUIElement`)
instead of Windows UI Automation, and evaluated on Pages, Numbers and Keynote.

An agent declares *which* control it wants (`visit`), *what state* to set, and *what to observe*. Deterministic
code navigates the app's menus, inspector tabs, popovers and sheets, acts, verifies, and reports structured errors.

| Part | DMI paper | Code |
|---|---|---|
| Control extraction with stable ids | §4.1 | `src/macdmi/ax/snapshot.py` |
| UI Navigation Graph by DFS differential capture, contexts, blocklist | §4.1 | `src/macdmi/model/crawl.py` |
| Path-unambiguous forest, cost-based externalization, core topology | §3.2–3.3 | `src/macdmi/model/{forest,prune,serialize}.py` |
| `visit` executor (reverse search, retries, fuzzy matching) | §3.4, §4.3 | `src/macdmi/runtime/{commands,executor}.py` |
| State / observation declarations | §3.5 | `src/macdmi/runtime/interfaces.py` |
| Retrieved forest slice (setting S4) | — | `src/macdmi/runtime/retrieve.py` |
| UFO2-style agent (HostAgent + AppAgent) for settings S1–S4 | §5.1 | `src/macdmi/agent/` |
| Tasks, checkers, runner, failure analysis, tables and figures | §5 | `tasks/iwork.yaml`, `src/macdmi/eval/` |
| MCP server | — | `src/macdmi/server.py` |

The four settings: **S1** GUI-only (labelled screenshot + accessibility control list), **S2** GUI + the navigation
forest as text, **S3** GUI + DMI (`visit` and the state/observation interfaces), **S4** GUI + DMI with a retrieved
slice of the forest instead of the whole core topology.

Differences from the Windows implementation are documented in [docs/OS_DIFFERENCES.md](docs/OS_DIFFERENCES.md).
The results are summarised in [docs/RESULTS.md](docs/RESULTS.md).

## Repository layout

```
src/macdmi/
  ax/          AX layer: element wrapper, app launch/quit, CGEvent input and screenshots, control snapshots
  env.py       per-run reset (builds the fixture document through AppleScript)
  apple.py     AppleScript helpers
  model/       offline phase: crawl -> forest -> prune -> serialize (build.py), stability experiment
  runtime/     online phase: visit parsing and execution, interfaces, S4 retrieval
  agent/       HostAgent/AppAgent, observations, actions, prompts, OpenRouter client
  eval/        tasks, AppleScript checkers, runner, failure judge, analysis, paper tables
  server.py    MCP server (stdio)
configs/apps/  blocklist, contexts, fixtures and forest parameters per app
tasks/         iwork.yaml: task instructions, setup steps and checkers
topologies/    crawled forests for Pages, Numbers and Keynote 16.0 (inputs to S2-S4)
stability/     RQ1 stability experiment (relaunch, resize, language)
results/final/ logged data of the final evaluation round (see below)
docs/          OS differences, results summary, generated reports (docs/results/)
paper/         project report (report/) and poster (poster/)
scripts/       checker verification, sweep walkthrough, upstream topology extraction
tests/         unit tests and fake-AX tests (no permissions needed)
```

## Setup

Requires macOS (tested on 27.2.1), Python 3.14, and Pages / Numbers / Keynote 16.0.

```bash
python3.14 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env   # then add OPENROUTER_API_KEY (only needed for paid runs)
.venv/bin/pytest       # unit and fake-app tests; no permissions needed
```

Live commands need **Accessibility**, **Screen Recording** and **Automation** permission for the app that runs them
(your terminal), in System Settings → Privacy & Security. Resetting a run clears the iWork recent-fonts list, which
also needs **Full Disk Access**. Live commands quit and relaunch the app and send keystrokes: do not use the keyboard
or mouse while they run.

Run module commands with `PYTHONPATH=src` (as below). If the repository lives in iCloud Drive, macOS hides the
editable-install `.pth` file and Python 3.13+ skips it; `PYTHONPATH=src` works either way.

## Usage

```bash
export PYTHONPATH=src

# Offline phase: crawl an app and build its forest -> topologies/<app>/16.0/
.venv/bin/python -m macdmi.model.build pages [--budget 600]   # also numbers, keynote
.venv/bin/python -m macdmi.model.build pages --republish     # re-apply configs/apps rules to the stored crawl, no app
.venv/bin/python -m macdmi.model.build pages --resume        # continue a stored crawl
.venv/bin/python -m macdmi.model.stability pages             # RQ1 stability -> stability/pages/<condition>/

# Checkers: every checker fails on the fixture and passes when the task is solved
.venv/bin/python scripts/verify_checkers.py

# Whole evaluation pipeline with a scripted LLM (no API calls, $0)
.venv/bin/python -m macdmi.eval.runner --plan pilot --sweep dry --dry-run

# MCP server over stdio
.venv/bin/python -m macdmi.server pages
```

### Reproducing the final evaluation round

The final round ran 12 single-surface tasks (`final/simple`, 192 runs) and 18 multi-surface tasks
(`final/complex`, 288 runs) in settings S1–S4 with `openai/gpt-6.1-terra` and `openai/gpt-6-luna` through
OpenRouter, two repeats each, prompt version v2. These runs cost money and take over the Mac for hours.
Sweeps resume: finished runs are skipped.

```bash
.venv/bin/python -m macdmi.eval.runner --plan final_complex --sweep final/complex --prompts v2 [--max-key-usage <$>]
.venv/bin/python -m macdmi.eval.runner --plan final_simple  --sweep final/simple  --prompts v2 [--max-key-usage <$>]
.venv/bin/python -m macdmi.eval.failures final/complex       # LLM judge proposes a failure label per failed run
.venv/bin/python -m macdmi.eval.failures final/simple
```

Tables and figures are computed only from the logged data, so they can be regenerated without re-running anything:

```bash
.venv/bin/python -m macdmi.eval.analysis final/complex --out docs/results/final_complex   # report.md + F1-F3
.venv/bin/python -m macdmi.eval.analysis final/simple  --out docs/results/final_simple
.venv/bin/python -m macdmi.eval.analysis --crawl-only                                    # docs/results/crawl_summary.md
.venv/bin/python -m macdmi.eval.report                     # paper numbers, tables, figures -> paper/report/generated/
.venv/bin/python paper/poster/poster_figures.py            # poster charts -> paper/poster/figures/
.venv/bin/python scripts/walkthrough.py final/simple       # every prompt, screenshot, reply and action of a sweep
cd paper/report && tectonic macdmi.tex                     # report PDF
```

## Results

`results/final/{simple,complex}/` holds everything the final round logged, joined by `run_id`:

| File | Contents |
|---|---|
| `env.json` | commit, macOS and app versions, topology and prompt hashes, models, providers, prices |
| `runs.jsonl` | one line per run: task, setting, model, repeat, success and checker details, steps, time, tokens, cost |
| `calls.jsonl` | one line per LLM call: prompt sections, token usage, cost, serving provider, latency, parsed reply |
| `actions.jsonl` | one line per action: type, target, result and error code, retries, fuzzy matches, duration |
| `retrievals.jsonl` | S4 retrieval queries and the controls they returned |
| `failure_labels.csv` | failure category proposed by the LLM judge for every failed run |
| `budget.json`, `console.log`, `diag/` | spend tracking, the runner's console output, screenshots and AX dumps saved when a run's reset failed |
| `runs/<run_id>/` | per call: the full prompt, the reply, raw and annotated screenshots |

Generated reports: [docs/results/final_complex/report.md](docs/results/final_complex/report.md),
[docs/results/final_simple/report.md](docs/results/final_simple/report.md) and
[docs/results/crawl_summary.md](docs/results/crawl_summary.md). Manual configuration effort (RQ1) is counted in
[docs/results/manual_effort.csv](docs/results/manual_effort.csv).

## Upstream conformance tests (optional)

The forest schema matches the upstream DMI release. To compare against its Windows topologies:

```bash
git clone --depth 1 https://github.com/dmi-interface/DMI docs/reference/DMI
.venv/bin/python scripts/extract_upstream_topologies.py
.venv/bin/pytest -m upstream
```
