# MacDMI

MacDMI lets an LLM agent on macOS name the control it wants, such as "Slide → Show Slide Numbers on All Slides", while
deterministic code does the clicking. It works with Pages, Numbers and Keynote.

[![Platform: macOS](https://img.shields.io/badge/platform-macOS%2027-lightgrey)](#prerequisites)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue)](pyproject.toml)
[![Report (PDF)](https://img.shields.io/badge/report-PDF-b31b1b)](paper/report/macdmi.pdf)

![On multi-surface tasks, declaring targets (S3, S4) cuts the LLM calls an agent spends on navigation](paper/poster/figures/steps_by_depth.png)

*LLM calls an agent spends per task, beyond the three every run needs, on our iWork-mini benchmark. The agent works
GUI-only (S1), with the app's navigation map as text (S2), or by declaring targets through MacDMI (S3, S4). The
declarations pay off when the controls are spread over several menus, sidebar tabs and pop-ups.*

**Why it matters.** GUI agents spend about one LLM call per click. Reaching a setting buried in menus and sidebars
takes long, fragile chains of calls. The Declarative Model Interface (DMI; Wang, Li and Chen, *From Imperative to
Declarative*, EuroSys '26) moves that navigation into code, but it runs only on Windows. MacDMI is a declarative
interface for macOS, built on the Accessibility API (`AXUIElement`). On tasks whose changes are spread over several
surfaces, it cut GPT-6.1 Terra's LLM calls per task by **41.7%** and its cost per task by **28%**. Every interface we
tested solved nearly every task.

📄 [Project report (PDF)](paper/report/macdmi.pdf) · 🖼️ [Poster (PDF)](paper/poster/macdmi_poster_final.pdf) ·
📊 [Results summary](docs/RESULTS.md) ·
🗂️ [Full evaluation results (`feature/macdmi-full` branch)](https://github.com/srisatyavinay/MacDMI/tree/feature/macdmi-full)

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Results](#results)
- [Project structure](#project-structure)
- [Running tests](#running-tests)
- [Known issues and next steps](#known-issues-and-next-steps)
- [Key challenges](#key-challenges)
- [Team and acknowledgments](#team-and-acknowledgments)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Navigation-forest crawler.** It presses every reachable control in an app and records which click reveals which
  control. The result is a *navigation forest*: one click path to every control. No app source code or API is needed.
- **Declarative executor.** `visit([id, ...])` walks each target's stored path from whatever is on screen, fills
  text fields, and returns a structured result per target (`NOT_FOUND`, `TIMEOUT`, ...). Seven more declarations set
  or read state: scroll position, line and paragraph selection, control selection, toggles, and text values.
- **Retrieval variant (S4).** Instead of the whole forest (17–24K tokens), the agent sees only the 20 controls
  closest to its current sub-task, found by embeddings plus BM25. This keeps most of the gain with a third of the
  prompt.
- **MCP server.** The same interface is available to any MCP client (`python -m macdmi.server pages`).
- **iWork-mini benchmark.** 30 Pages, Numbers and Keynote tasks. Each has a scripted start document and an
  AppleScript checker that fails before the task and passes after a scripted solution.
- **Reproducible evaluation.** The full logs of 480 runs are included, and every table and figure is regenerated
  from them with one command, without re-running anything.

## How it works

```mermaid
flowchart LR
  subgraph Offline["Offline (once per app version)"]
    A[Fixture document<br/>+ contexts] --> B[Differential<br/>AX crawl]
    B --> C[Navigation graph<br/>+ config rules]
    C --> D[Navigation forest<br/>+ core topology]
  end
  subgraph Online["Online (every agent step)"]
    E[AppAgent LLM] -->|"visit([id, ...])"| F[Executor:<br/>path walk]
    F --> G[AX actions<br/>on the app]
    G -->|per-target results, errors| E
  end
  D -->|"whole core topology (S3)<br/>or retrieved controls (S4)"| E
```

1. **Crawl.** For each *context* (a starting selection, such as selected text in Pages or a selected shape in
   Keynote), the crawler presses candidate controls depth-first. It diffs the Accessibility tree before and after
   each press and records the new controls as children. After each press it restores the app with the cheapest step
   that works: Escape, undo, or a relaunch. A blocklist keeps it away from Save, Print and Quit.
2. **Build.** Cycles are removed and controls with several parents are copied or moved into a shared subtree, so
   every control has exactly one path. The agent's prompt gets a depth-limited *core topology*, and long lists such as
   font names are folded behind `further_query`.
3. **Execute.** The agent declares targets. The executor finds where each path meets the current screen, closes
   anything covering it, presses the rest of the path, and reports what happened. When a declaration cannot finish a
   step, the agent falls back to ordinary clicks and keystrokes.

The agent is a UFO2-style HostAgent and AppAgent pair. We compare four settings that differ only in the AppAgent's
prompt and permitted functions:

| Setting | The agent gets |
|---|---|
| **S1** GUI-only | a labelled screenshot, the list of accessible controls, GUI actions (click, type, keys, scroll) |
| **S2** GUI + forest | S1 plus the core topology as text, but no declarations |
| **S3** GUI + DMI | S1 plus `visit`, `further_query`, the seven declarations and the core topology |
| **S4** GUI + DMI, retrieved | S3 with 20 retrieved controls and `search_controls` instead of the core topology |

What had to change from Windows UI Automation to macOS Accessibility is documented in
[docs/OS_DIFFERENCES.md](docs/OS_DIFFERENCES.md).

## Tech stack

- **Language:** Python 3.14
- **macOS access:** PyObjC (`ApplicationServices` for Accessibility, `Quartz` for input events and screenshots,
  `Cocoa`), plus AppleScript for start documents and checkers
- **LLMs:** OpenRouter through the `openai` client: `openai/gpt-6.1-terra` and `openai/gpt-6-luna`, and
  `text-embedding-3-small` for S4 retrieval
- **Server:** Model Context Protocol (`mcp` 1.x, stdio)
- **Analysis:** matplotlib, Pillow, tiktoken, PyYAML
- **Report:** LaTeX (ICML 2026 template), built with Tectonic
- **Apps under test:** Pages, Numbers and Keynote 16.0

## Getting started

### Prerequisites

- macOS (tested on 27.2.1) with Pages, Numbers and Keynote 16.0, for live crawls, runs and the MCP server.
  Tests and the analysis also run without the apps.
- Python 3.14 (`brew install python@3.14`)
- An [OpenRouter](https://openrouter.ai) API key, only for runs that call an LLM
- Optional: [Tectonic](https://tectonic-typesetting.github.io) (`brew install tectonic`) to rebuild the report

### Installation

```bash
git clone https://github.com/srisatyavinay/MacDMI.git
cd MacDMI
python3.14 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest        # unit and fake-app tests; no permissions needed
```

### Environment variables

```bash
cp .env.example .env    # then set OPENROUTER_API_KEY in .env
```

`.env` is gitignored, so never commit a real key. The key is needed only for runs that call an LLM, the failure judge,
and building S4's embedding cache. Tests, dry runs and the analysis need no key.

### macOS permissions (live commands only)

In **System Settings → Privacy & Security**, give the app that runs the commands (your terminal or editor):

- **Accessibility**, to read and press controls
- **Screen Recording**, for screenshots
- **Automation**, for AppleScript to drive Pages, Numbers and Keynote
- **Full Disk Access**, because resetting a run clears the iWork recent-fonts list

Live commands quit and relaunch the app and send keystrokes, so leave the keyboard and mouse alone while they run.

> **Note:** run module commands with `PYTHONPATH=src`, as below. If the repository is in iCloud Drive, macOS hides
> the editable install's `.pth` file and Python 3.13+ skips it. `PYTHONPATH=src` works either way.

## Usage

### Regenerate the results from the logged data (no Mac apps, no API key)

```bash
export PYTHONPATH=src
.venv/bin/python -m macdmi.eval.analysis final/complex --out /tmp/final_complex
```

This reads `results/final/complex/` and writes a `report.md` with every table, plus the F1–F3 figures. The output is
identical to [docs/results/final_complex/report.md](docs/results/final_complex/report.md). An excerpt:

```text
## RQ2 · T3 Results across interfaces and models (paper Table 3)
| Interface | Knowledge | Model | SR | Steps | Time (s) | Tokens/task | $/task (succ.) | ...
| GUI-only | / | GPT-6.1 Terra (medium) | 100.0% (36/36) | 10.19 | 61.5 | 78690 | 0.0751 | ...
| GUI+DMI | Nav.forest | GPT-6.1 Terra (medium) | 100.0% (36/36) | 5.94 | 47.2 | 129606 | 0.0538 | ...
| GUI+DMI (retrieved) | Retrieved forest | GPT-6.1 Terra (medium) | 100.0% (36/36) | 6.58 | 43.1 | 57172 | 0.0524 | ...
```

### Use MacDMI from an MCP client

```bash
.venv/bin/python -m macdmi.server pages     # also numbers, keynote; stdio transport
```

Tools: `get_topology`, `further_query` and `visit` (forest ids); `observe` (labelled controls on the current screen);
and the state and observation declarations, which act on labels from the latest `observe`.

### More commands

```bash
export PYTHONPATH=src

# Offline phase: crawl an app and build its forest -> topologies/<app>/16.0/
.venv/bin/python -m macdmi.model.build pages [--budget 600]   # also numbers, keynote
.venv/bin/python -m macdmi.model.build pages --republish      # re-apply configs/apps rules to the stored crawl, no app
.venv/bin/python -m macdmi.model.build pages --resume         # continue a stored crawl
.venv/bin/python -m macdmi.model.stability pages              # stability experiment -> stability/pages/<condition>/

# Checkers: every checker fails on the start document and passes once the task is solved
.venv/bin/python scripts/verify_checkers.py

# Whole evaluation pipeline with a scripted LLM (drives the apps, but makes no API calls and costs $0)
.venv/bin/python -m macdmi.eval.runner --plan pilot --sweep dry --dry-run
```

### Reproducing the final evaluation round

The final round ran 12 single-surface tasks (`final/simple`, 192 runs) and 18 multi-surface tasks (`final/complex`,
288 runs) in S1–S4 with Terra and Luna through OpenRouter, two repeats each, with prompt version v2. It cost
$14.90 and took about 6 hours of Mac time. Sweeps resume, so finished runs are skipped.

```bash
.venv/bin/python -m macdmi.eval.runner --plan final_complex --sweep final/complex --prompts v2 [--max-key-usage <$>]
.venv/bin/python -m macdmi.eval.runner --plan final_simple  --sweep final/simple  --prompts v2 [--max-key-usage <$>]
.venv/bin/python -m macdmi.eval.failures final/complex     # an LLM judge proposes a failure label per failed run
.venv/bin/python -m macdmi.eval.failures final/simple
```

Rebuild every table and figure from the logs:

```bash
.venv/bin/python -m macdmi.eval.analysis final/complex --out docs/results/final_complex   # report.md + F1-F3
.venv/bin/python -m macdmi.eval.analysis final/simple  --out docs/results/final_simple
.venv/bin/python -m macdmi.eval.analysis --crawl-only                                    # docs/results/crawl_summary.md
.venv/bin/python -m macdmi.eval.report                    # report numbers, tables and figures -> paper/report/generated/
.venv/bin/python paper/poster/poster_figures.py           # poster charts -> paper/poster/figures/
(cd paper/report && tectonic macdmi.tex)                  # report PDF
```

## Results

480 runs: 30 tasks × 4 settings × 2 models × 2 repeats. The full analysis is in the
[report](paper/report/macdmi.pdf) and [docs/RESULTS.md](docs/RESULTS.md).

| Finding | Number |
|---|---|
| Success | At the ceiling: Terra solved 240/240 runs and Luna 233/240, so the comparison rests on effort |
| Multi-surface tasks, Terra, S3 vs S1 | LLM calls per task 10.19 → 5.94 (−41.7%). Calls beyond the fixed three −59% (95% CI 38–72%). Cost −28% |
| Single-surface tasks | No measurable change: every interval includes zero |
| Forest as text only (S2) | Helps Terra (−32% core calls) but barely Luna (−3%) |
| Retrieval (S4) | Prompt per call 31.2K → 10.9K tokens, keeping most of S3's reduction |
| Build | 35–74 crawl minutes per app, with 9–12 config items per app plus 34 shared rules |
| Stability | IDs are 100% stable across relaunch and resize, but only 60–75% of stored click paths replay after a restart |

### Logged data

`results/final/{simple,complex}/` holds the final round's logs, joined by `run_id`. The runner also writes per-run
folders (`runs/<run_id>/`, with every prompt, reply and screenshot). They are left out of `main` for size, and no
table or figure needs them.

> **Full evaluation results:** the [`feature/macdmi-full`](https://github.com/srisatyavinay/MacDMI/tree/feature/macdmi-full)
> branch has everything left out of `main`:
> - the per-run folders of all 480 final runs (`results/final/{simple,complex}/runs/`: every prompt, reply and
>   screenshot, about 210 MB);
> - the earlier development sweeps (pilots, smoke tests, `main1`, `complex1`, `numbers_ms1/2`) with their reports;
> - the full development history and project log.
>
> It is the development branch, so its layout and README differ from `main`'s. To get only that branch:
> `git clone --branch feature/macdmi-full --single-branch https://github.com/srisatyavinay/MacDMI.git`

| File | Contents |
|---|---|
| `env.json` | commit, macOS and app versions, topology and prompt hashes, models, providers, prices |
| `runs.jsonl` | one line per run: task, setting, model, repeat, success and checker details, steps, time, tokens, cost |
| `calls.jsonl` | one line per LLM call: prompt sections, token usage, cost, serving provider, latency, parsed reply |
| `actions.jsonl` | one line per action: type, target, result and error code, retries, fuzzy matches, duration |
| `retrievals.jsonl` | S4 retrieval queries and the controls they returned |
| `failure_labels.csv` | failure category proposed by the LLM judge for every failed run |
| `budget.json`, `console.log`, `diag/` | spend tracking, the runner's console output, and screenshots and AX dumps saved when a run's reset failed |

Generated reports: [final_complex](docs/results/final_complex/report.md),
[final_simple](docs/results/final_simple/report.md) and [crawl_summary](docs/results/crawl_summary.md). The manual
configuration effort is counted in [manual_effort.csv](docs/results/manual_effort.csv).

## Project structure

```
src/macdmi/
  ax/          Accessibility layer: element wrapper, app launch/quit, CGEvent input, screenshots, control snapshots
  model/       offline phase: crawl -> forest -> prune -> serialize (build.py), stability experiment
  runtime/     online phase: visit parsing and execution, state/observation declarations, S4 retrieval
  agent/       HostAgent/AppAgent, observations, actions, prompts, OpenRouter client
  eval/        tasks, AppleScript checkers, runner, failure judge, analysis, report tables and figures
  env.py       per-run reset (builds the start document through AppleScript)
  apple.py     AppleScript helpers
  server.py    MCP server (stdio)
configs/apps/  blocklist, contexts, fixtures and forest parameters per app
tasks/         iwork.yaml: iWork-mini instructions, setup steps and checkers
topologies/    crawled forests for Pages, Numbers and Keynote 16.0 (inputs to S2-S4)
stability/     stability experiment data (relaunch, resize, French UI)
results/final/ logged data of the final evaluation round
docs/          macOS vs Windows differences, results summary, generated reports
paper/         project report (report/) and poster (poster/)
scripts/       checker verification, upstream topology extraction
tests/         unit tests and fake-AX tests (no permissions needed)
```

Where each part of the DMI design lives:

| Part | Code |
|---|---|
| Control extraction with stable ids | `src/macdmi/ax/snapshot.py` |
| Navigation graph by differential capture, contexts, blocklist | `src/macdmi/model/crawl.py` |
| Path-unambiguous forest, externalization, core topology | `src/macdmi/model/{forest,prune,serialize}.py` |
| `visit` executor (path search, retries, fuzzy matching) | `src/macdmi/runtime/{commands,executor}.py` |
| State and observation declarations | `src/macdmi/runtime/interfaces.py` |
| Retrieved forest slice (S4) | `src/macdmi/runtime/retrieve.py` |
| UFO2-style agent for S1–S4 | `src/macdmi/agent/` |
| Tasks, checkers, runner, failure analysis, tables and figures | `tasks/iwork.yaml`, `src/macdmi/eval/` |

## Running tests

```bash
.venv/bin/pytest                                   # 50 unit and fake-app tests; no apps or permissions needed
```

Optional conformance tests check that the forest schema matches the upstream (Windows) DMI release:

```bash
git clone --depth 1 https://github.com/dmi-interface/DMI docs/reference/DMI
.venv/bin/python scripts/extract_upstream_topologies.py
.venv/bin/pytest -m upstream
```

## Known issues and next steps

- **Stored click paths do not always replay.** After a restart, only 60–75% of sampled paths reach their control,
  because the crawler credits a press with leftovers of earlier presses. Next step: replay every path at build time
  and keep only those that reproduce.
- **Declarations check the control, not the document.** `set_texts` wrote 50% into Keynote's opacity field and read
  50% back, but the shape stayed opaque because the field was never committed. Next step: commit, then verify the
  document property.
- **`visit` flips toggles instead of setting them.** Declaring an already-checked menu item turns it off. Next step:
  let `visit` declare a target state ("Bold on").
- **Coverage gaps.** Keynote's forest has no font list, slide-transition list or slide-size pop-up, so tasks that
  need them fall back to GUI clicks.
- **Scope.** One Mac, iWork 16.0, an English UI (apart from the stability test) and two models from one vendor. Each
  new app version needs a new crawl, and each new app needs a person to write its rules.

## Key challenges

- **No Windows UI Automation patterns on macOS.** Each declaration had to be mapped onto AX actions and settable
  attributes (for example, `AXRangeForLine` → `AXSelectedTextRange` for line selection).
- **Identifiers that are not unique.** Many iWork menu items expose their action selector as `AXIdentifier`, shared by
  up to 16 items. Falling back to the visible name for these made 832 of 845 ids unique.
- **Selection-dependent inspectors.** iWork's sidebars change with the selection, so the crawler runs once per
  context, and toolbar insert buttons are treated as leaves. Without that rule, reaching a font-size field went
  through inserting a text box.
- **Restoring state after every press.** Most crawl time goes to undoing a press (Escape, undo, or a relaunch with a
  fresh document) so the next press starts from the same state.
- **Fair, cheap evaluation.** Start documents are rebuilt and recent-font lists cleared before every run, and every
  checker is verified both ways. All 480 runs cost $14.90.

## Team and acknowledgments

Built by **Sri Satya Vinay Venneti**, **Aiden Dsouza**, **Samir Khanna** and **Arshdeep Singh Bhatia** (University of
Michigan) for *CSE 585: Advanced Scalable Systems for Agentic AI*, Fall 2026.

- The design follows DMI: Wang, Li and Chen, *From Imperative to Declarative: Towards LLM-friendly OS Interfaces for
  Boosted Computer-Use Agents* (EuroSys '26), and its [open-source release](https://github.com/dmi-interface/DMI).
- The agent baseline follows UFO2 (Zhang et al., 2025).
- Claude Code was used as a coding assistant. See the report's AI Disclosure Statement.

For questions, open an issue. The authors' emails are in the [report](paper/report/macdmi.pdf).

## Contributing

This is a finished course project, but issues and pull requests are welcome. Please run `.venv/bin/pytest` before
opening a pull request, and record any new macOS-vs-Windows difference in
[docs/OS_DIFFERENCES.md](docs/OS_DIFFERENCES.md).

## License

No license has been chosen yet, so all rights are reserved by the authors. Ask the authors before reusing the code.
