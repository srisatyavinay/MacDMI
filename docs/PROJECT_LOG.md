# Project log: MacDMI (`aiden-dev` line)

This is the running record of everything done on this branch: code, findings, decisions, experiments and runs. **Every agent and every person adds an entry before finishing a task or committing** (see `CLAUDE.md`). Newest entries go at the bottom of the timeline. Decisions also go in the Decisions list.

The goal is to port DMI (Wang, Li, Chen, *From Imperative to Declarative*, EuroSys '26; `docs/Windows_DMI.pdf`) from Windows UI Automation to macOS Accessibility, and to answer the CSE 585 proposal's research questions:
- **RQ1:** build cost, coverage and stability of the navigation forest;
- **RQ2:** efficiency, declarative vs imperative, and whether the forest or the interface matters;
- **RQ3:** where it fails, and why.

Team: Aiden Dsouza, Arshdeep Singh, Samir Khanna, Sri Satya Vinay Venneti.

### Entry template

```
### YYYY-MM-DD · <commit or "uncommitted"> · <short title> (<author>)
- What: ...
- Why: ...
- Files: ...
- Verified: <commands run and their results, or "not verified">
- Open: <follow-ups, risks>
```

---

## Timeline

### 2026-10-07 · `5680d21` · Initialize README (Sri Satya Vinay Venneti)
- What: an empty repository with a one-line README. This is the shared root of `main`, `feature/dev` and `aiden-dev`.

### 2026-11-11 · `472f272` · Scaffold MacDMI and add the app-independent DMI core (Aiden Dsouza)
- **What, setup:**
  - `pyproject.toml`: Python ≥ 3.14; dependencies are pyobjc (ApplicationServices, Quartz, Cocoa), openai, anthropic, python-dotenv, pyyaml, tiktoken, python-docx, openpyxl and python-pptx; pytest marker `upstream`, excluded by default.
  - `.gitignore`: `.env`, `docs/reference/`, `results/*` except `results/summary/`, `probe_out/` and `tasks/*/files/`.
  - `.env.example`: OpenAI and Anthropic key slots.
  - `README.md` and `CLAUDE.md`, with the working rules: ask, don't assume; no fallbacks; short code; log every OS difference.
- **What, `docs/OS_DIFFERENCES.md`:** maps Windows UIA to macOS AX across:
  - the API, identifiers and descriptions;
  - windows, menus, sheets and the `AXObserver`;
  - the state/observation interfaces and their AX equivalents;
  - CGEvent input and per-version topologies;
  - parts reimplemented from the paper, and deliberate deviations from upstream.

  It also lists **9 open decisions**:
  1. licence;
  2. screenshots in S1;
  3. the externalization threshold and core depth;
  4. models and effort;
  5. OSWorld-W download;
  6. API budget;
  7. `select_paragraph` on AX;
  8. serializer settings per app;
  9. the collapse list per app.
- **What, code (all of it runs without app access):**
  - `src/macdmi/model/forest.py` (paper §3.2):
    - `remove_back_edges` turns the graph into a single-source DAG;
    - `externalized_nodes` does cost-based selective externalization, bottom-up;
    - `build_forest` writes the upstream schema (`unique_id`, `original_node_id`, `parent_node`, `tree_root_id`, `navigation_path`, `is_ref`/`ref_to`, `subtree_root`/`defines`) and names copies `_copyN`.
  - `src/macdmi/model/prune.py` (§3.3): `core_topology` applies the depth limit and the collapse list, and drops orphaned shared subtrees.
  - `src/macdmi/model/serialize.py` (§3.3, §4.2): the compact `name(type)(desc:..)_id[children]` text, the id map, `entry_ref_data` and `further_query`. Reported byte-identical to upstream on its Office forests.
  - `src/macdmi/runtime/commands.py` (§3.4):
    - `parse_visit` handles control, edit, shortcut and exclusive `further_query` commands; invalid input raises instead of being skipped;
    - `filter_leaf_targets` drops navigation targets and the shortcuts that follow them;
    - `resolve_path` resolves strict `entry_ref_id` chains into shared subtrees.
  - `src/macdmi/ax/element.py`: a **read-only** AX wrapper: attributes, action names, whether an attribute is settable, children, and `CFEqual`/`CFHash` equality.
  - `scripts/probe_ax.py`: a read-only dump and summary of an app's AX tree.
  - `scripts/extract_upstream_topologies.py`: extracts upstream's 6 Office topology files from the repomix dump.
- **What, tests:**
  - `tests/test_forest.py`: back edges, unreachable nodes, clone vs externalize, one consistent path per node, core depth and collapse.
  - `tests/test_commands.py`: parsing, rejecting bad input, exclusive `further_query`, the leaf filter, main-tree and subtree resolution, bad entry refs.
  - `tests/test_serialize.py`: compact format, `entry_ref_data`.
  - `tests/test_upstream.py` (marker `upstream`): id map equals upstream's; every node resolves; rebuilding the forest at thresholds 0, 50 and 10⁹ keeps upstream's click paths.
- **Not done in this commit:** the probe was never run, because it needs Accessibility permission. There is no crawler, executor, state/observation interfaces, agent, eval or MCP server yet.

### 2026-11-30 · uncommitted · Branch review, model and app checks, documentation (Sri Satya Vinay Venneti with Claude Code)
- **Tests:** in a scratch worktree of `472f272`, ran `PYTHONPATH=src python3.14 -m pytest -q`: **22 passed, 15 deselected**. The deselected tests are the `upstream` ones; they can't run because `docs/reference/` (the upstream dump and fixtures) is not on this machine. The scratch worktree was removed afterwards.
- **Gap analysis against the proposal:**
  - Present and paper-faithful: forest, pruning, serialization and `visit` parsing.
  - Missing: crawler (UNG builder) and an AX control-ID scheme; executor (navigation, retries, fuzzy matching); state/observation interfaces; AX write and input layer; agent; tasks, checkers and runner; MCP server (proposal contribution 1); destructive-control safety.
  - None of RQ1–RQ3 can be answered on this branch yet.
- **Comparison with `feature/dev`:**
  - `feature/dev` runs end to end (TextEdit/Calculator, 24/24 manual-agent runs), but simplifies the paper: its forest keeps only the shortest path per control, and it has no core pruning or `visit` grammar.
  - This branch is the more faithful one; `feature/dev` is the more complete one.
- **Models checked** (OpenRouter `/api/v1/models/openai/<slug>/endpoints` JSON and OpenAI's model docs, fetched 2026-11-30):

  | | `openai/gpt-6.1-terra` | `openai/gpt-6-luna` |
  |---|---|---|
  | Input | text, image (OpenRouter also lists file) | text, image (OpenRouter also lists file) |
  | Context / max output | 1.05M / 128K | 1.05M / 128K |
  | Effort levels | none, low, medium (default), high, xhigh, max | same |
  | OpenAI standard tier, per 1M tokens | input $1, cached input $0.05, cache write $1.25, output $5 | $0.10, $0.01, $0.125, $0.50 |
  | Supported parameters | `response_format`, `structured_outputs`, `tools`, `reasoning` | same |

  - Both models also have a flex tier at half price and a fast tier at double price.
  - OpenAI's docs say Terra's tool calling needs the Responses API, and Luna's Chat Completions function calling works only at effort none. Agent actions will therefore use JSON structured output, not tools.
- **Apps checked:** Pages, Numbers and Keynote are installed ("Creator Studio" app names), all version 16.0, with bundle IDs `com.apple.Pages`, `com.apple.Numbers` and `com.apple.Keynote`. Each ships a scripting dictionary (`.sdef`), so AppleScript can build fixtures and check results.
- **Docs:** rewrote `CLAUDE.md` (scope, mandatory project log, evaluation logging rule, reference notes), wrote this log, and added `AGENTS.md`, which points to `CLAUDE.md`.
- **Files:** `CLAUDE.md`, `docs/PROJECT_LOG.md`, `AGENTS.md`.
- **Verified:** the facts above were checked against `git log`/`git show`, the test run, the fetched pages, and the apps' `Info.plist` files.
- **Open:**
  - `docs/Windows_DMI.pdf` is untracked; decide whether it moves to the gitignored `docs/reference/`.
  - The implementation plan below still needs approval before coding starts.

### 2026-11-30 · uncommitted (`feature/macdmi-full`) · Build of the full pipeline, before any paid run (Sri Satya Vinay Venneti with Claude Code)
- **What, setup:**
  - Created branch `feature/macdmi-full` from `aiden-dev` (`472f272`).
  - Cloned upstream DMI into `docs/reference/DMI`; `scripts/extract_upstream_topologies.py` now copies its 6 Office topology files. `pytest -m upstream`: 15 passed.
  - Dependencies: dropped anthropic and the Office libraries, added `mcp>=1.2,<2`; `.env.example` now holds only `OPENROUTER_API_KEY`.
- **What, AX layer (`src/macdmi/ax/`):**
  - `element.py` gained actions, `perform`, `set_attr`, frame and pid. Reads take an optional `errors` dict, so `kAXErrorFailure` is recorded, not fatal (user decision).
  - New: `app.py` (launch, force quit, AppleScript activate, front-most read from CGWindowList), `input.py` (CGEvent keys, text, mouse; per-window screenshots), and `snapshot.py`, which builds control IDs `primary|ControlType|3 ancestors` tagged by surface (menubar, menu, popover, sheet, window).
- **What, environment:**
  - `apple.py` and `env.py` do the per-run reset: force quit, AppleScript launch, build the fixture document, open it, dismiss stray windows, then apply setup steps (keys, type, press, select a canvas object, select paragraphs, resize, AppleScript).
  - A failed reset saves a screenshot and the window list, then retries once.
- **What, offline phase:**
  - `model/crawl.py`: DFS differential capture per selection context. Menus are read structurally. State is restored by Escape, then closing the window, then an undo stack (re-select the previous tab, toggle a checkbox again), then a full reset. A failing probe costs one reset, not the context.
  - `model/build.py` runs the pipeline and writes `topologies/<app>/16.0/`; `model/stability.py` runs the relaunch, resize and French-language checks.
  - Per-app `configs/apps/*.yaml` hold the fixture, contexts and collapse list; `common.yaml` holds the blocklist regexes and serializer parameters.
- **What, online phase:**
  - `runtime/executor.py`: `visit`, with reverse search on the topmost surface, closing surfaces, retries, fuzzy matching (names plus ancestors, with an identifier veto), structured error codes and blocklist refusal.
  - `runtime/interfaces.py`: the 7 state/observation interfaces.
  - `server.py`: the MCP server.
- **What, agent and evaluation:**
  - `agent/`: UFO2-style HostAgent and AppAgent, the labelled screenshot, prompts adapted from upstream, and the OpenRouter client with its budget stop.
  - `tasks/iwork.yaml`: 12 tasks with AppleScript checkers.
  - `eval/runner.py`, `failures.py`, `analysis.py`; `scripts/verify_checkers.py`.
- **Findings** (also in OS_DIFFERENCES):
  - NSWorkspace's front-most app goes stale in a process without a run loop, so front-most is read from CGWindowList.
  - Launching an iWork app without a document shows the Open panel, which steals focus.
  - Keynote can't set the current slide by script, so its fixture puts a rectangle on both slides.
  - iCloud Drive re-hides the editable-install `.pth`, so module commands need `PYTHONPATH=src`.
- **First full crawl (22:40–23:03), broken:**
  - Every context ended with a fatal error, and the error handler threw away the context stats:
    - Pages "text": an AppleScript reset timed out after 120 s.
    - Numbers, both contexts: an untitled window with no Cancel or close button appeared while launching.
    - Keynote "slide": `AXPress` was unsupported (-25206).
    - Keynote "shape": an AppleScript timeout.
  - Fixes:
    - stats survive a fatal error;
    - a probe that throws is recorded and followed by a reset;
    - controls are pressed with an action they support;
    - untitled windows get time to finish loading;
    - `start_scripting` now catches the subprocess timeout;
    - reset failures save a diagnosis and retry once;
    - new metrics `crawl_errors` and `failed_contexts`.
- **Files:** everything under `src/macdmi/` except the four `472f272` model and runtime modules (`forest.py`, `prune.py`, `serialize.py`, `commands.py`); also `configs/`, `tasks/`, `tests/fakeax.py`, `tests/test_runtime.py`, `scripts/verify_checkers.py`, `CLAUDE.md`, `AGENTS.md`, `README.md`, `docs/OS_DIFFERENCES.md`, `pyproject.toml`, `.gitignore` and `.env.example`.
- **Verified (live, no API spend):**
  - snapshot (Pages 0.1–0.5 s); `fresh()` on all 3 apps (about 4–6 s each);
  - executor visits: a menu path, an inspector checkbox behind tabs, reverse search, parse errors;
  - interfaces on the Pages body;
  - annotated screenshot alignment;
  - **all 12 checkers** fail on the fixture and pass once solved (`scripts/verify_checkers.py`);
  - a dry run of the runner with a scripted LLM;
  - analysis renders every table and figure.
  - `pytest`: 36 passed, plus 15 upstream passed.
- **Root cause of the reset hangs** (spotted on screen by Sri Satya Vinay Venneti during the Pages re-crawl):
  - The alert was "crawl_pages.pages can't be opened right now. The file format is invalid."
  - The fixtures were saved under `results/fixtures/` inside the repo, which is in iCloud Drive, and every reset reopened a package iCloud was probably still syncing.
  - The alert is app-modal and blocks AppleScript, hence the 120 s timeouts.
  - **Fix:** fixtures now live in `~/Library/Caches/macdmi/fixtures` (`env.FIXTURES`), and the document is not reopened after `build_fixture` saves it (`App.launch(reopen=False)`).
  - **Verified:** two consecutive `fresh()` calls per app, 4.2–5.1 s each, with no alert.
  - **Follow-on change:** `tasks.prepare` and the runner now pass a diagnostics folder instead of a scratch folder.
- **Relaunch after every probe** (also spotted on screen by Sri Satya Vinay Venneti; the second full crawl was stopped after 13 min):
  - **Diagnosis:**
    - In Pages and Numbers, Escape with nothing open clears the selection, so the inspector leaves the context's controls.
    - Pages' Format inspector has two tab bars (`Text`; `Style | Layout | More`) whose controls share one 3-ancestor id path. The undo for pressing "Layout" therefore re-selected "Text", which is selected in the *other* bar, instead of "Style".
  - **Fixes:**
    - The crawler's restore order gains a **reselect** step, which re-applies the context's setup steps (Cmd+A, or select the shape or cell) before falling back to a relaunch.
    - Tab undo finds the previously selected sibling by its real `AXParent`, not by the id path.
    - The Numbers "cell" context now selects B2 explicitly by AppleScript.
  - **Verified with a 150 s Pages test crawl:**

    | | Probes | Full relaunches | Restored by |
    |---|---|---|---|
    | Before | 17 | 12 | |
    | After | 29 | 5 | 17 undo, 5 Escape, 2 none |

    The relaunches left are after "Update" (redefine a paragraph style), a real document change. On Numbers, Escape changed the state (41 controls gone) and reselect restored it exactly.
  - Third full crawl started after these fixes; stopped after 16 min.
- **Color-panel loop** (spotted on screen by Sri Satya Vinay Venneti: "it is going through the colors of pencils again and again"):
  - **Diagnosis:**
    - The inspector's "Colors window" button opens the system color panel, a floating window titled "Text Color". The crawler then probed every tab and every swatch in it, and each swatch recolours the text.
    - While the panel is open, the **document stays the focused window**. "Close the extra window" pressed the focused window's close button, which **closed the document**, so every probe ended in a relaunch.
  - **Fixes:**
    - `Crawler._close_extra` closes a sheet, or a window that is not `AXMain`, by its Cancel/Close/Done/OK button or its close button. It never closes the document. This is the same rule as the executor's `_close_top`.
    - New `leaf_windows` in `common.yaml` (`.*Colou?rs?`, `Fonts`): controls in these system panels are recorded in the graph but not probed (paper §4.1: data-like items are not explored).
    - Restore tries Escape at most twice, then the close step, which also handles sheets.
    - The crawl log now prints one line per probe.
  - **Verified:**
    - Live: with the color panel open, `restore()` closed the panel and nothing else (`restore_close` 1, no reset). The document stayed open.
    - `pytest`: 36 passed.
  - Fourth full crawl started; stopped at probe 2 after both probes relaunched. In a step-by-step replay right afterwards the same probes needed no relaunch. A manual click on the Mac during the crawl (the color popover was open in the user's screenshot) is the likely cause.
- **Cmd+Z and a visited set:**
  - A 180 s test crawl with no interference: 41 probes; 20 restored by undo, 5 by Escape, 3 by reselect, 6 needed nothing, and **5 relaunches, all after the same "Update" button** (redefine a paragraph style), probed 5 times under different parents.
  - **Fixes:**
    - Each control is probed **once per context** (the paper's DFS visited set). Edges from every revealing parent are still recorded.
    - **Cmd+Z** (user's suggestion) is tried before a relaunch: at most two Cmd+Z presses, each followed by reselect. It reverts probes that edit the document, such as style updates and color swatches. Counted as `restore_cmdz`.
  - Fifth full crawl started.
  - Pages, first 134 probes: 54 Cmd+Z, 24 undo, 17 Escape, 7 relaunches. The relaunches cluster in the format controls of a table that a probe inserted (column reference tabs, header row count, caption, title, font size).
- **Open:**
  - **Raise the Cmd+Z limit** from 2 to about 4 for probes inside an inserted table (agreed with Sri Satya Vinay Venneti; do it after the fifth crawl finishes). Inserting the table and then changing it are probably separate undo steps.
  - Consider treating "Column X reference tab" as data, not navigation.
- **Decision (Sri Satya Vinay Venneti, 00:11): no crawl time cap.**
  - `budget_s` was removed from the app configs, and `CrawlConfig.budget_s` now defaults to None, so each context runs until no candidate is left. `--budget` still sets a cap for test crawls.
  - Numbers and Keynote in the fifth crawl load the new code. Pages had already started with its 1500 s cap, so it is re-crawled without a cap after Keynote; its capped log is kept as `results/logs/crawl_pages_capped.log`.
  - Mac time for uncapped crawls is not bounded in advance; it counts against the 6 h limit.
- **Fifth crawl, results** (Pages capped at 1500 s; Numbers uncapped; stopped before Keynote by decision of Sri Satya Vinay Venneti at 01:34 to save Mac time; the queued uncapped Pages re-crawl was cancelled):

  | | Pages (text) | Numbers (cell + shape) |
  |---|---|---|
  | Crawl time | 25.0 min | 73.5 min (42 + 32) |
  | Probes / relaunches | 276 / 20 | 544 / 39 and 429 / 28 |
  | UNG nodes / edges / merge nodes | 1,894 / 2,977 / 146 | 2,896 / 4,679 / 467 |
  | Forest nodes / clones / shared subtrees | 3,332 / 1,384 / 19 | 5,235 / 2,374 / 23 |
  | Core nodes / **core tokens** / tokens per control | 3,304 / **59,992** / 18.2 | 5,196 / **93,758** / 18.0 |
  | Coverage / blocked controls / unexplored candidates | 91.2% / 184 / 14 of 50 | 92.9% / 222 / 0 of 153 |
  | Failed contexts / probe errors | 0 / 1 (budget) | 0 / 15 |

  - **Errors seen in Numbers:**
    - AX -25204, "cannot complete", on "New sheet" and "Shape".
    - Replays where "Settings…" was not on screen.
    - The setup step's canvas object "Rectangle" not found after a reset (shape context).
    - **"Print Without Preview…" and "Save as Template…" were probed.** The blocklist regexes `Print…?` and `Save( As)?…?` miss them. Neither had any effect: AX -25205 and an AppleScript error.
  - **Time went to data-like items** (Numbers shape context): 64 "Row N reference tab", 25 "Column X reference tab", about 80 color swatches and about 18 chart-type thumbnails, all inside tables and charts that probes had inserted.
  - **Core topologies are far larger than planned** (60K and 94K tokens against the planned 15–18K). Every S2/S3 prompt carries one, so they must shrink before any paid run.
- **Pending changes, awaiting the go-ahead:**
  - widen the blocklist (`Print.*`, `Save.*`, `Customize Toolbar…`);
  - record but don't probe data-like items (row/column reference tabs, swatch grids, chart-type thumbnails);
  - Cmd+Z limit 2 → 4;
  - shrink the core (core depth, collapse list);
  - crawl Keynote.

---

## Decisions

| Date | Decision | By |
|---|---|---|
| 2026-11-30 | Continue the paper-faithful line from `aiden-dev`, on a new branch (`feature/macdmi-full`), porting useful parts of `feature/dev` (AX app/input layer, safety denylist, MCP server, env reset, fake-UI testing) | Sri Satya Vinay Venneti |
| 2026-11-30 | Apps: **Pages, Numbers and Keynote only.** No Microsoft apps; TextEdit and Calculator are not in the evaluation | Sri Satya Vinay Venneti |
| 2026-11-30 | Models: **`openai/gpt-6.1-terra`** at medium effort (main) and **`openai/gpt-6-luna`** at medium effort (small), via OpenRouter, standard tier, pinned provider, no fallbacks. Terra at effort none is optional if time allows | Sri Satya Vinay Venneti |
| 2026-11-30 | Hard limits: **$30** of API spend (OpenRouter key credit limit plus a runner stop at $27) and **6 h** of machine time for crawls and runs | Sri Satya Vinay Venneti |
| 2026-11-30 | Baseline observation: screenshot plus labelled AX tree, as in UFO2. The code draws the labels automatically (alphabetic labels from AX positions); no human labelling of screenshots | Sri Satya Vinay Venneti |
| 2026-11-30 | RQ3 failure labels: an LLM judge proposes each label; a person confirms it | Sri Satya Vinay Venneti |
| 2026-11-30 | Implementation plan approved; build everything first, then add the API key, run a smoke test, then the final sweep | Sri Satya Vinay Venneti |
| 2026-11-30 | AX reads failing with `kAXErrorFailure` (-25200, about 0.1% of reads) are **recorded, not fatal**: the attribute counts as absent, the failure is stored on the node (`ax_errors`) and counted in crawl metrics; every other AX error still raises | Sri Satya Vinay Venneti |
| 2026-11-30 | The OpenRouter key goes in `.env` (gitignored), added by the user; agents never see or print it | Sri Satya Vinay Venneti |
| 2026-12-01 | Crawls have no time cap: each context explores until no candidate is left (`--budget` only for test crawls) | Sri Satya Vinay Venneti |

---

## Evaluation design (approved 2026-11-30)

**Matrix:**
- **Tasks:** 12, four per app, one per tier (single-step, deep navigation, stateful/dialog, multi-step). Fixtures are built by AppleScript; checkers read the document through AppleScript.
- **Runs:**
  - Terra S1 + S3 × 12 tasks × 2 repeats = 48;
  - Terra S2 (ablation) × 12 × 1 = 12;
  - Luna S1 + S3 × 6 tasks × 1 = 12;
  - **72 runs** plus 6 pilots, with a 30-step cap.
- **Estimate:**
  - ≈ $13–20 and about 840 LLM calls;
  - ≈ 75 min of crawls, 15 min of stability re-crawls, 20 min of pilots, 3.6 h of sweep, 45 min of buffer.
- **Pilot gate:** if runs take more than 3.5 min, cut the main comparison to 1 repeat. If 2 min or less, add Terra effort-none.

**Report outputs:**

| # | Output | Paper equivalent |
|---|---|---|
| T1 | Build table: graph, forest and core sizes, core tokens, tokens per control, crawl time, manual effort, coverage | §5.2 |
| T2 | Stability under relaunch, resize and language change | proposal only |
| T3 | Main results: SR, Steps, Time, tokens and $ per interface × model | Table 3 |
| F1 | Success rate bars | Fig. 5a |
| F2 | Normalized core steps | Fig. 5b |
| S1 | One-shot rate | §5.3 |
| T4 | Token and latency overhead, by prompt section | §5.4 |
| F3 | Policy vs mechanism failure donuts | Fig. 6 |
| T5 | Failure subcategories | §5.6 |
| T6 | Executor reliability | §3.4–4.3 |
| T7 | Per-task appendix | none |
| E1 | Example trajectory | Table 1 |
| D1 | Interface → AX mapping | Table 2 |

**Definitions (as in the paper):**
- SR = successful runs ÷ all runs.
- Steps = LLM calls in a run, including UFO2's fixed 3.
- Steps, Time, tokens and $ are averaged over successful runs only.
- Core steps = steps − 3. "Normalized" means averaged over the tasks that every compared interface solved.

**Logging schema** (all under `results/<sweep_id>/`, joined by `run_id`):
1. `env.json`: commit, macOS and app versions, topology hashes, models, effort, provider, prices, prompt hashes.
2. `runs.jsonl`: one line per run, with task, system, model, repeat, success plus checker details, end status, steps and core steps, time breakdown, tokens, cost and final summary.
3. `calls.jsonl`: one line per LLM call, with per-section prompt token counts, API usage and cost, the provider and model that served it, latency and the parsed response.
4. `actions.jsonl`: one line per action, with type, target, result and error code, retries, fuzzy match, controls pressed and duration.
5. `runs/<run_id>/`: raw and labelled screenshots, control-list text and the full prompt for each step; for failed runs, the final document state.
6. `topologies/<app>/16.0/crawl_meta.json`: crawl metadata per context, plus the probe dumps used for coverage.
7. `docs/results/manual_effort.csv`: filled in by hand from the first day of crawler work.
8. `docs/results/failure_labels.csv`: the judge's proposal and the human's final label.
9. `stability/<app>/<condition>/`: re-crawls, ID diffs and replay results.

Pilots must produce every file above, and `analysis.py` must render every output from the pilot data, before the sweep starts.

---

## Next steps
1. Approve the implementation plan, then create `feature/macdmi-full` from `aiden-dev`.
2. Phase 0:
   - get the upstream DMI code into `docs/reference/` and run `pytest -m upstream`;
   - create `.venv` with Python 3.14 and add `mcp>=1.2,<2`;
   - grant Accessibility, Screen Recording and Automation permissions;
   - make one cheap call per model to confirm images, effort and JSON output, and to measure image token counts.
3. Phase 1: complete the AX layer and probe Pages, Numbers and Keynote in each selection context. Settle open decisions 3, 7, 8 and 9.
