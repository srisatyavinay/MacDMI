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
- **Where the core tokens went** (measured offline):
  - Core depth barely matters: Pages is 60.0K tokens at depth 6, 58.0K at depth 4 and 44.4K at depth 3. The size comes from breadth:
    - the font list, about 248 fonts under "Font family"; the collapse list said "Font", which never matched;
    - the toolbar insert galleries (Table, Chart, Shape): each thumbnail inserts an object, and that object's whole inspector was mapped again under every thumbnail;
    - Numbers' row and column reference tabs, about 600 nodes each.
- **Changes (approved by Sri Satya Vinay Venneti, 01:45):**
  - Blocklist: `Save.*` and `Print.*` (these had missed "Save as Template…" and "Print Without Preview…"), `Customize Toolbar…?`, and the table-data rule `(Row \d+|Column [A-Z]+) reference tab`.
  - New `galleries: [Table, Chart, Shape]`: controls revealed by those toolbar buttons are recorded but not probed.
  - The collapse lists gain `Font family`, `Browse Content Hub` and `Colors window`.
  - The Cmd+Z limit goes from 2 to 4.
  - New `build --republish`: re-applies the current rules to a stored crawl without the app (`apply_rules`). The crawled graph is kept as `ung_raw.json`.
  - `unreachable_dropped` no longer counts blocklisted nodes.
- **Republished Pages and Numbers** (no re-crawl):

  | | Pages | Numbers |
  |---|---|---|
  | UNG nodes | 1,894 → 1,177 | 2,896 → 1,608 |
  | Forest nodes | 3,332 → 1,274 | 5,235 → 2,101 |
  | Core tokens | 59,992 → **12,209** | 93,758 → **26,557** |
  | Tokens per control | 18.2 → 12.5 | 18.0 → 13.9 |
  | Coverage (in topology ÷ all seen) | 91% → **57%** | 93% → **52%** |
  | Blocked | 205 | 896 |
  | Dropped as gallery-only | 696 | 614 |

  The coverage drop is the inspectors of objects that gallery probes inserted, such as a new chart's or a new shape's format panel. These are excluded by rule, and no task needs them. **The RQ1 table must report both coverage figures.**
- **Mac time decision** (Sri Satya Vinay Venneti, 01:45): keep 2 repeats and cut tasks instead (e.g. 8 of 12). The exact list is set at the pilot gate from measured minutes per run.
- **Both versions kept** (Sri Satya Vinay Venneti: "do not delete the old topology"):
  - `topologies/{pages,numbers}/16.0_unfiltered/` holds the pre-rule outputs, regenerated from `ung_raw.json` with the old collapse lists. They reproduce the original metrics exactly: core 59,992 and 93,758 tokens, coverage 91.19% and 92.91%. The only difference is the blocked count, 183 and 221 against 184 and 222, because one blocked control per app is also a graph node.
  - `16.0/` is the filtered version, which the executor and the agent use.
  - Keynote is being crawled with the new rules already active, so it has no unfiltered version.
- Keynote crawl started (uncapped, new rules).
- **Crawl resume** (Sri Satya Vinay Venneti: continue the Pages crawl from where it stopped, not from scratch):
  - `build --resume` loads the stored graph (`ung_raw.json`), observed and blocked controls. In each context it skips the top-level candidates whose `(name, role)` the earlier probe log already covers; each entry is skipped once.
  - Probe-log entries now record the uid.
  - New context stats are appended with `"resumed": true`, and crawl times add up. In the metrics, a resumed context's candidate counts come from its latest run.
  - The Pages log has 36 top-level probes, matching the 50 − 14 split exactly.
  - Queued to start once the Keynote crawl ends. Pages `16.0/` is first copied to `results/backups/`; `16.0_unfiltered/` is untouched.
  - Test `test_crawl_resume_skips_probed_candidates`; `pytest`: 37 passed.
- **Keynote crawl** (uncapped, new rules), 01:39–02:34:
  - Slide context: 371 probes, 62 relaunches, 4 errors, 29.5 min. Shape context: 312 probes, 49 relaunches, 9 errors, 25.6 min.
  - Most relaunches come after transition and build effects (Dissolve, Appear, Blur, Sparkle…), which Cmd+Z doesn't fully revert.
  - In the shape context, the state after a reset differed from the baseline 3 times; Keynote reopens on the last-viewed slide.
- **Pages resume**, 02:34–02:45: skipped 36 probed candidates and explored the other 14 (117 probes, 6 relaunches, 7 errors, 5 of them "Mail Merge" not on screen during replay). All 50 candidates are now explored.
- **Final topologies** (`16.0/`, rules applied):

  | | Pages | Numbers | Keynote |
  |---|---|---|---|
  | Crawl time | 35.2 min (25.0 + 10.2 resumed) | 73.5 min | 55.2 min |
  | Probes / relaunches / errors | 393 / 26 / 8 | 973 / 67 / 15 | 683 / 111 / 13 |
  | UNG nodes / edges | 1,723 / 1,820 | 1,608 / 1,782 | 1,123 / 1,703 |
  | Forest nodes / clones / shared subtrees | 1,831 / 127 / 1 | 2,101 / 916 / 5 | 2,192 / 1,392 / 11 |
  | **Core tokens** / tokens per control | **18,699** / 12.2 | **26,557** / 13.9 | **34,345** / 15.9 |
  | Coverage (in topology ÷ all seen) | 65.2% | 51.6% | 83.0% |
  | Candidates explored | 50 / 50 | 153 / 153 | 88 / 88 |

  The RQ1 numbers are read from `crawl_meta.json`; the ones here are for orientation.
- **Open:**
  - Keynote's core (34K tokens) is the largest, inflated by the transition and build effect lists. Collapsing those (no re-crawl needed) is proposed, not done.
  - Keynote's post-reset baseline differed 3 times (last-viewed slide); check before the stability run.
- **Live `visit` check on the final topologies** (5 sampled leaves per app, seed 11, each app set up in its *first* context only): **3 of 15 reached** (1 per app).
  - **8 NOT_FOUND at step 0:** the path's first control is not on screen. Most of these leaves belong to the *other* context (a color well in the shape inspector, a font list), so setting up only the first context is not a fair test.
  - **3 NOT_ENABLED:** a precondition was missing ("Comment" and "Paper selection" disabled).
  - **1 TIMEOUT:** a font menu item (`(_NS:8)`) never appeared after opening "Font family".
  - **The sample is dominated by data-like leaves** (color swatches, font names, paper sizes), because the full forest still contains them.
  - **Finding:** the forest does not record which context (selection state) a control needs, so the stability replay (which also uses only the first context) cannot set it up. This must be fixed before the stability run.
  - Stopped here at Sri Satya Vinay Venneti's request: nothing is to be scheduled until the next steps are agreed.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Context-aware replay, final topologies, crawl summary (Sri Satya Vinay Venneti with Claude Code)
- **Why:** the live `visit` check reached 3 of 15 leaves. Sri Satya Vinay Venneti asked for the code fixes to be completed before any experiment, the per-app numbers to be written down, and then a real-LLM smoke test of S1, S2 and S3. Mac time from here on is capped at 4 h.
- **Code:**
  - **`Topology.full_path`:** a node inside a shared subtree is entered through its lowest-numbered reference stub, as `visit` does with `entry_ref_id`. `Executor.reach` uses it; it had used the subtree-relative `navigation_path`, which starts mid-UI and fails with NOT_FOUND at step 0.
  - **Context tags:**
    - The crawler records each context's start-screen window controls (`stats["baseline"]`).
    - `build.tag_contexts` sets `node["contexts"]` ([] = any): menu-bar roots mean any context; a start-screen root ties a node to its contexts; a window root that no baseline holds adds nothing.
    - `build --baselines` captures the baselines for crawls made before this change, then republishes.
    - `contexts.json` (name, description, steps) is written with each topology.
    - On NOT_FOUND or NOT_ENABLED, the executor appends a hint, e.g. "This control appears when a shape is selected."
  - **`stability.py`:**
    - Samples navigation leaves of the **core** topology, split evenly over contexts. It leaves out data-list items (a parent with 40 or more leaf children), blocklisted controls and reference stubs.
    - Replays each leaf in its own context.
    - Falls back to a full reset when re-applying the context fails.
    - `result.json` gains `replay_by_context`.
  - **Configs:**
    - Context descriptions added.
    - Shape-select steps wait 1.5 s: Keynote's inspector needs more than 0.5 s to switch, so the first baseline capture saw the slide inspector in both contexts.
    - Keynote's slide context starts with Escape: the fixture opens with its last-made shape selected.
    - Keynote's collapse list gains `Add an Effect` and `Customize Presenter Display…` (core 34,345 → **24,823** tokens).
  - **Runner:** the `smoke` plan is now `pages_bold_title` in S1, S2 and S3 with Terra (3 runs).
  - **`analysis --crawl-only`** writes `docs/results/crawl_summary.md`: T1 for the filtered and unfiltered versions, T1b crawl detail, and the new T1c per-context table (minutes, probes, restores by kind, relaunches, errors). T1c is also in the full report.
- **Findings:**
  - **Keynote's slide context was crawled with the rectangle partly selected,** because the fixture leaves its last-made shape selected. Its slide-only controls may be under-explored. This is a known limitation; the context was not re-crawled.
  - **Some start-screen controls changed id between crawl time and now:** the third ancestor was `[Unnamed]` at crawl time and `(_NS:131)` now. That is ID instability, and goes into RQ1.
  - **Reaching a leaf presses the controls on its path,** so it can change the document. For example, reaching a control under "Title" toggles the slide's Title checkbox.
- **Verified:**
  - `pytest`: 38 passed (new tests: full path through a shared subtree, context tagging, hint).
  - **Live `visit` check per context:** 16 of 16 sampled navigation leaves reached (Pages 6/6, Numbers 6/6, Keynote 4/4), up from 3/15. The run then stopped on the reselect failure, which is now handled.
- **Mac time:** about 15 min for baselines and checks.
- **Final numbers:** in `docs/results/crawl_summary.md` (generated); the core tokens are Pages 18,699, Numbers 26,557 and Keynote 24,823.
- **Dry smoke** (scripted LLM, $0):
  - The first attempt failed in setup on all 3 runs: "text area 'Body' not found". Pages' body text area reports its name "Body" only sometimes (now all 4 text areas are unnamed).
  - **Fix:** the setup step `{select_paragraphs: body}` now means the document-body text area, i.e. the one with the most text (`env.body_text_area`); `pages_bold_title` uses it.
  - Re-verified **all 12 checkers** (`scripts/verify_checkers.py`): each fails on the fixture and passes when solved.
  - Re-ran the dry smoke: 3/3 runs complete end to end. The per-call prompt sections show that S1 has no topology, S2 and S3 carry the Pages core (18,699 tokens), and S3 adds passive `get_texts` (108 tokens).
- **Fixes found while writing up the exact prompt flow** (asked for by Sri Satya Vinay Venneti before the smoke test):
  - **Checkboxes as visit targets.**
    - In iWork, turning a checkbox on can show options: Bold shows the paragraph style's "Update" button; Keynote's Dissolve, Appear and Blur show "Duration", "Change" and so on. The crawler therefore made them non-leaf nodes (Pages 18, Numbers 8, Keynote 50 checkboxes), and the leaf filter, like upstream's, would have dropped `visit` on Bold (the smoke task) and on Dissolve (`keynote_dissolve`).
    - **Fix:** `commands.TOGGLE_TYPES = {"CheckBox"}`; a CheckBox target is always functional. The forest prompt says so. This is a deliberate deviation from upstream (OS_DIFFERENCES §8).
    - Test `test_checkbox_with_revealed_options_is_still_a_target`. Upstream conformance: 15 passed.
  - **Logging.**
    - The HostAgent's system tokens had the topology subtracted even though its prompt has none, which inflated `image_tokens_est` by about 18.7K on HostAgent calls in S2 and S3. Fixed.
    - Every call now writes its exact prompt (`callNN_<agent>.prompt.txt`) and reply (`callNN_<agent>.response.json`) next to the screenshots, as the evaluation plan requires.
  - **Passive `get_texts`:** Pages exposes the body through 4 identical text areas, so the text was sent 4 times. Duplicates are now coalesced, and paragraph breaks (`\r`) are shown as ¶.
  - `pytest`: 39 passed. The dry smoke was re-run (3/3 complete) to capture the exact prompts.
- **Walkthrough document** (asked for by Sri Satya Vinay Venneti, so the whole evaluation process can be reviewed end to end):
  - New `scripts/walkthrough.py <sweep>` writes `results/<sweep>/WALKTHROUGH.md` from the sweep's logs, with nothing abbreviated: environment; model settings and prices; both output schemas; per run the task entry, the exact fixture AppleScript and setup steps; per call the exact image sent, the request parameters, the full system prompt (navigation forest included), the full user text, the raw reply, API usage and cost, prompt-section token counts, and every executed action with its result; then the checker and the run record.
  - `OpenRouterLLM` now logs the request parameters with each call (`usage["request"]`).
  - `env.fixture_script` is shared by the harness and the walkthrough.
  - Tested on the dry run (`results/dry_smoke/WALKTHROUGH.md`, 167 KB; the full Pages core appears in both the S2 and S3 AppAgent prompts).
- **Ready for the smoke test.** The API key is present in `.env` (gitignored; its value was not read). Waiting for Sri Satya Vinay Venneti to say "start".
- **Next:** `--plan smoke --sweep smoke1` (Terra, `pages_bold_title` in S1, S2 and S3; estimated under $0.50), then `scripts/walkthrough.py smoke1`.
- **Smoke attempt 1** (Sri Satya Vinay Venneti: "start"): all 3 runs ended at the first call with `401 API key expired`. **$0 spent.** The records were moved to `results/smoke1_failed_expired_key/` so a re-run is not skipped by resume.
  - **Fixes:**
    - The runner stops the sweep on Authentication, PermissionDenied or NotFound errors instead of trying every run.
    - Before a paid sweep it checks the key with OpenRouter's free `GET /key` (`llm.key_status`) and prints the key's limit, usage and remaining credit, but never the key.
  - `key_status()` confirms the key is expired.
  - **Waiting for a new key.**
- **Smoke test `smoke1`** (new key, after Sri Satya Vinay Venneti said "start"):
  - The key check passed: credit limit **$50** (the agreed hard limit is $30; the runner still stops at $27). **Total spent: $0.1021.**

  | Run | Result | Calls (core) | Cost | Agent time | What the AppAgent did |
  |---|---|---|---|---|---|
  | S1 | HARNESS_ERROR | 2 | $0.0116 | – | replied `click_input O` (bold), but Pages had already quit; see below |
  | S2 | **success** | 4 (1) | $0.0427 | 14.8 s | `click_input O`, then FINISH |
  | S3 | **success** | 4 (1) | $0.0478 | 20.0 s | `visit [{"id": 348}]` (bold, path `[bold]`, pressed in 1.41 s, no fuzzy match or retry), then FINISH |

  - The checker read `HelveticaNeue-Bold` in S2 and S3.
  - **Per call:** HostAgent calls are about 3.4K input tokens, about 2.9 s, about $0.005. S2/S3 AppAgent calls are about 24K input tokens; the first costs about $0.031, and the second about $0.007 with 19.7–20.3K cached. Calls take 2.7–7.4 s. Reasoning was 0–17 tokens per call at medium effort; outputs were 50–103 tokens. Served by `openai/gpt-6.1-terra` via OpenAI each time.
  - **S1 failure:**
    - About 5 s into the run, Pages logged "Handling Quit AppleEvent" (03:21:03.988) and quit cleanly. The AppAgent's click then found its control gone (STALE_CONTROL), and the next observation failed.
    - The harness never sends a Quit Apple Event; it only force-terminates. The sender is not in the logs. VS Code was briefly frontmost at 03:20:57–59. A Quit Apple Event usually comes from a user action (Dock → Quit, Cmd+Tab then Q) or another app.
    - **Fix:** `observation.observe` raises `AppQuit` ("…is no longer running: it quit or crashed during the run (not caused by an agent action)") instead of a confusing lookup error. `FakeApp.is_running` added; `pytest`: 39 passed.
  - **Walkthrough:** `results/smoke1/WALKTHROUGH.md` (304 KB): every prompt (forest included), image, reply, action, usage and checker result.
  - **Open:**
    - Re-run S1 (about $0.02) so the GUI-only flow is complete.
    - Consider lowering the key's credit limit to $30.
- **Review of the walkthrough** (Sri Satya Vinay Venneti: "where is the graph passed in the prompt for S2 and S3?"):
  - **Serializer bug found.**
    - The forest is meant to be one line per tree. A description with line breaks (Pages paper sizes: "US Letter: 216 by 279 mm\n  Top 4.06 mm…") split the Pages main tree mid-node across two lines (15,948 + 37,449 characters). **The smoke1 S2/S3 prompts were sent with this split.**
    - **Fix:** `serialize.description` joins the lines of a description with single spaces before truncating. Upstream conformance still passes (15), as does `pytest` (39).
    - Republished all three topologies; token counts are unchanged. `core.txt` now has 1 line per tree: Pages 2 (1 shared subtree), Numbers 6 (5), Keynote 12 (11). The `16.0_unfiltered/` copies keep the old serialization.
  - **Walkthrough:** each S2/S3 run gets a section "The navigation forest in this run's AppAgent prompts (indented for reading)": the same core topology, one control per line with its `visit` id, `<leaf>` marks and shared-subtree links. The exact prompt text is unchanged in the system-prompt blocks.
- **Before smoke 2:**
  - The runner retries a run once when the app quits externally mid-run (`AppQuit`). The interrupted attempt's log lines and folder are relabelled `<run_id>__interrupted1` and recorded with `"excluded": true`; `analysis` and `failures` skip excluded records. Test `test_interrupted_attempt_is_set_aside`.
  - The `smoke` plan takes `--tasks`.
- **Smoke test `smoke2`** (`pages_font_courier`, "Change the font of all the text in the document to Courier.", Terra, S1/S2/S3; Sri Satya Vinay Venneti: "start"). **Spent $0.4550** (total so far $0.557).

  | Run | Result | Calls | Cost | Behaviour |
  |---|---|---|---|---|
  | S1 | FAIL (agent) | 10 | $0.054 | Cmd+A, opened Font family, saw only "Courier New", searched the Fonts panel (Cmd+T), reported FAIL ("Courier New is a different font") |
  | S2 | HARNESS_ERROR | 30 (cap) | $0.298 | same; the HostAgent re-assigned 6 times; after the cap the checker's AppleScript timed out (a dialog or menu left open) |
  | S3 | FAIL (agent) | 11 | $0.103 | same, **never used `visit`**: the font names sit under the collapsed "Font family" node, so they are not in the core; reaching them takes `further_query` |

  - **Root cause: the task is infeasible on this Mac.** Only "Courier New" is installed; plain Courier is absent on macOS 27 (`NSFontManager`: one Courier family, "Courier New"). The agent's refusal to substitute was correct.
  - **The checker verification missed it.** The AppleScript solution set "Courier", and the check only tested `contains "Courier"`. **This was my error in task design.**
  - **Fix:** `checks.run_checks` now records an AppleScript timeout as a failed check ("a modal dialog or open menu blocks the app") instead of a harness error.
  - **Proposed, awaiting approval:** reword the task to "Courier New", with the check `all_contain CourierNew` (PostScript `CourierNewPSMT`), re-verify the checker, and re-run as `smoke3`.
  - Walkthrough: `results/smoke2/WALKTHROUGH.md`.
- **Review of the observation against the paper and upstream** (questions from Sri Satya Vinay Venneti while reading the smoke2 walkthrough):
  - **Who labels the screenshots:** our code (`observation.observe` / `_annotated`), from the Accessibility tree, every step. Letters A, B, …, AA; a red box and a yellow tag per control; clean and annotated window side by side in one PNG (at most 2400 px wide). No person or model is involved.
  - **The paper (§5.1, Baseline)** says the same in outline: "the baseline labels accessible-tree controls and passes the labels in the prompt; … labels are alphabetic". It does not describe the image.
  - **Upstream UFO2 as shipped in the DMI repo** (`ufo/agents/processors/app_agent_processor.py`, `ufo/config/config_dev.yaml`) also uses letter labels (`annotation_type="letter"`) and concatenates the clean and annotated screenshots (`CONCAT_SCREENSHOT: True`). **Where we differ:**
    1. `INCLUDE_LAST_SCREENSHOT: True`: the AppAgent also gets the previous step's screenshot with the acted-on controls highlighted. We don't send it.
    2. The control list carries each control's value (`datavalue`), with empty `DataItem` runs compressed (`compress_dataitem_controls`). Ours has only label, text and type.
    3. `CONTROL_LIST` includes `ListItem`, `TreeItem`, `DataItem`, `ScrollBar`, `Document`, `Image`, `Spinner` and `Hyperlink`. **Our observation reused the crawler's navigation-only control roles**, so list and outline rows, table cells and scroll bars are never labelled (`snapshot` also stops descending at `AXRow` and `AXCell`).
    4. Box colours per control type (`ANNOTATION_COLORS`, font size 22); we use one colour.
    5. The HostAgent gets a desktop screenshot; ours gets the app window (equivalent with one app).
  - **What this means in practice:**
    - **In the macOS Fonts panel, the "Courier New" row has no label,** so it can only be picked by coordinates or the keyboard. **No scrollable list has a label,** so `wheel_mouse_input` and `set_scrollbar_pos` have no target. Numbers table cells can only be clicked by coordinates.
    - In Pages' Font family popup, by contrast, the font names are menu items and *are* labelled: in smoke2 S1, call 3, the list had `{label: "BQ", control_text: "Courier New", control_type: "MenuItem"}`. The agent could have clicked it, and declined only because the task asked for "Courier".
  - **Other smoke2 findings:**
    - Items of a long popup menu below its visible part still get labels, so a click on one would land off-screen.
    - In S2 the HostAgent re-assigned an impossible sub-task 6 times and used up all 30 calls ($0.298, 6× the cost of S3).
    - In S3 a collapsed node (e.g. "Font family") is serialized like a leaf, so the model cannot tell that `further_query` would reveal the fonts.
- **Proposed changes** (awaiting Sri Satya Vinay Venneti's decision; none implemented yet):
  1. Prompt: prefer labels; use `click_on_coordinates` for visible but unlabelled controls.
  2. Prompt: how to scroll or reach more of a list (`wheel_mouse_input` on a labelled list or scroll bar; type-to-select and the arrow keys in open menus; `set_scrollbar_pos` in S3).
  3. Mark collapsed nodes in the forest and tell S3 to `further_query` them (follow upstream's rendering if it has one).
  4. Cap HostAgent re-assignments at 2 per run (code, all settings).
  5. Label only controls actually on screen.
  6. Label rows, cells (compressed), scroll bars and scrollable lists, images, links and steppers, as in UFO2's `CONTROL_LIST`.
  7. Add control values (`datavalue`).
  8. Send the previous step's screenshot with the acted-on control highlighted.
  9. Per-type box colours (optional).
  10. Task fix: "Courier New", check `CourierNew`, re-verify.
  11. Free dry run, inspecting labelled screenshots of the Pages inspector, the Fonts panel and a Numbers table.
  12. `smoke3`: `pages_font_courier` and `numbers_bold_cell`, each in S1/S2/S3 (6 runs, about $0.40–0.80).
- **Decision** (Sri Satya Vinay Venneti, after asking "upstream annotation or ours?"; recommendation: match upstream on substance, keep only macOS-forced differences): **go ahead with all 12.**

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Observation aligned with upstream UFO2; prompt, harness and task fixes (Sri Satya Vinay Venneti with Claude Code)
- **What, observation** (`ax/snapshot.py`, `agent/observation.py`; details in OS_DIFFERENCES §4b):
  - `snapshot(observe=True)` also yields list and outline rows (named by their longest text), spreadsheet cells (address and content), scroll bars and named images, and sets `Control.visible` from the enclosing scroll areas, surface and screen. The crawler and executor are unchanged.
  - The control list carries `datavalue`; empty cells are compressed.
  - Tags are coloured by control type (UFO2's `ANNOTATION_COLORS`).
  - Only visible controls get a label.
  - The AppAgent gets the previous step's screenshot with the acted-on controls boxed (`previous_image`). Calls take captioned images (`llm(..., images=[(caption, b64)])`); the prompt file lists the captions.
  - **The screenshot is now a screen region** (window plus any open menu/popover/sheet; `input.screenshot_region`, `observation.capture_region`). Found in the visual check: with the per-window capture, the boxes of Pages' Font family popup menu (which extends past the document window) were shifted by about a row and to the right, and `click_input` on them would have missed.
- **What, prompts** (`agent/prompts.py`):
  - Describes both images and the `datavalue` field.
  - Prefer labels; `click_on_coordinates` only for visible, unlabelled things. Coordinates are fractions of the clean screenshot.
  - How to reach items out of view: `wheel_mouse_input` over a list or scroll bar; type to select or use arrows and Return in open menus.
  - The forest's `...` mark means `further_query` has more; S3 rule: `further_query` a marked node, then `visit` the returned id.
- **What, forest:** `prune.core_topology` marks nodes that lost children (`truncated`); `serialize` renders `[...]` or `,...` and keeps their descriptions. Republished: core tokens Pages 18,715, Numbers 26,575, Keynote 24,843 (+16–20 each). Pages has 4 marked nodes, e.g. `Fontfamily(desc:Choose the font family.)_82[...]`.
- **What, harness:** `agents.MAX_REASSIGN = 2`; a third HostAgent re-assignment ends the run as `REASSIGN_CAP`.
- **What, task:** `pages_font_courier` now asks for "Courier New", and the check is `all_contain CourierNew`; the verify solution is `CourierNewPSMT`.
- **Files:** `src/macdmi/ax/{snapshot,input}.py`, `src/macdmi/agent/{observation,agents,llm,prompts}.py`, `src/macdmi/model/{prune,serialize}.py`, `src/macdmi/eval/failures.py`, `scripts/{walkthrough,verify_checkers}.py`, `tasks/iwork.yaml`, `tests/test_runtime.py`, `docs/OS_DIFFERENCES.md`.
- **Verified:**
  - `pytest`: 43 passed (new: reassign cap, `datavalue` and empty-cell compression, `[...]` marker); upstream conformance: 15 passed.
  - **Live renders** (scratch, not committed):
    - Pages inspector: 68 labels, including 2 scroll bars.
    - Font family popup: 248 items, **23 labelled (the visible ones), boxes aligned**: A = Helvetica Neue … V = Arial.
    - Fonts panel: 280 rows, 14 visible and correctly named ("Helvetica Neue", "Regular", …); its search field (an `AXButton` with subrole `AXSearchField`), scroll bars, Collections and Font Size are labelled.
    - Numbers: 245 labels, including 154 cells ("B2" = "2.5"; empty runs compressed in the text list).
  - `scripts/verify_checkers.py pages_font_courier numbers_bold_cell`: both OK.
  - Scripted two-step S3 run on `pages_font_courier`: call 3 carried both images (previous, then current) with their captions; 4 steps, FINISH.
- **Open:**
  - The Numbers image is crowded with 154 cell boxes, mostly empty cells; it's acceptable, since the text list compresses them.
  - A floating panel (Fonts, Colors) is labelled only when it is the focused window.
- **Next:** `smoke3` (`pages_font_courier`, `numbers_bold_cell` × S1/S2/S3 with Terra, 6 runs), after Sri Satya Vinay Venneti says "start".
- **Smoke test `smoke3`** (Sri Satya Vinay Venneti: "go ahead"). **6/6 succeeded; spent $0.3669** (total so far $0.92). Walkthrough: `results/smoke3/WALKTHROUGH.md` (1.76 MB).

  | Run | Calls (core) | Cost | Agent s | What the AppAgent did |
  |---|---|---|---|---|
  | Courier New, S1 | 8 (5) | $0.057 | 64.9 | Cmd+A; opened Font family; typed "c", "o" to jump; scrolled the menu twice (`wheel_mouse_input`); clicked Courier New |
  | Courier New, S2 | 5 (2) | $0.055 | 40.5 | Cmd+A; opened Font family; clicked Courier New |
  | Courier New, S3 | 9 (6) | $0.099 | 44.0 | Cmd+A; **`further_query` on Font family (id 82)**; then the same GUI route as S1 (typed "c", scrolled twice, clicked) |
  | Bold cell, S1 | 5 (2) | $0.032 | 22.9 | clicked a cell label, then Bold |
  | Bold cell, S2 | 5 (2) | $0.065 | 25.3 | the same |
  | Bold cell, S3 | **4 (1)** | $0.060 | 18.4 | **one `visit [{"id": 1567, "entry_ref_id": [7]}]`** (Bold inside a shared subtree), FINISH |

  - The checkers read `CourierNewPSMT` ×4 and `HelveticaNeue-Bold`.
  - **The new observation was used as intended:** type-to-select and `wheel_mouse_input` scrolling in the menu, labelled cells, and a shared-subtree `visit` with `entry_ref_id`.
  - Prompt caching: about 20–28K cached of 25–34K input on S2/S3 calls after the first; about 1K (the system prompt) in S1.
- **Bug found:** the `further_query` result (13,976 characters, including Courier New's id) reached the model only through the step history, which truncates results to 400 characters. So the model never saw the font ids and fell back to the GUI.
  - **Fix:** the full output of the last step's `further_query` / `get_texts` is a prompt section of its own ("Full results of your last step's further_query / get_texts"); the history stays truncated. Upstream also returns the `further_query` answer to the model in full.
  - Test `test_further_query_result_reaches_next_prompt_in_full`; `pytest`: 44 passed.
- **Noted, not changed:** in the `further_query` text, menu items with no description show their uid as the description (e.g. `AcademyEngravedLET(desc:Academy Engraved LET|MenuItem|...)`). This is upstream's rule for nodes that need a description (`dup_need_desc`: empty description → uid). It is faithful, but noisy.
- **Next:** re-run Courier New in S3 to confirm the `further_query` → `visit` path (about $0.10), then the pilot.
- **Smoke `smoke3b`** (Courier New, S3 only; new runner flag `--settings`): **success, 10 calls, $0.0925** (total so far $1.02). Walkthrough: `results/smoke3b/WALKTHROUGH.md`.
  - The path now works: Cmd+A → **`further_query [82]`** (Font family) → **`visit [{"id": 151}]`** (Courier New) → FINISH.
  - The HostAgent then re-assigned once to have it verified (it appeared to doubt the inspector, which may show the insertion point's font). The AppAgent ran `select_paragraphs` (1–4) and `visit [151]` again, then FINISH; the HostAgent then said FINISH.
  - The verification detour (+4 calls) is genuine agent behaviour, recorded for RQ2/RQ3, not a harness issue.
- **Next:** the pilot (6 runs) to measure minutes per run, then the reduced main plan (2 repeats, fewer tasks), for Sri Satya Vinay Venneti to approve.
- **Recent-fonts contamination** (noticed by Sri Satya Vinay Venneti): Pages lists recently used fonts at the top of the Font family menu, and the list persists across runs.
  - In smoke3, Courier New sat there for S2 and S3 after S1 had chosen it.
  - My checker verification (`verify_checkers.py` applies each target font by AppleScript) also put the target fonts there: Courier New, then Wingdings 1–3 before `smoke4`. So **smoke4 is invalid.** It was interrupted by Sri Satya Vinay Venneti after it had started.
  - The list lives in Pages' sandboxed container, which this process cannot read without Full Disk Access. **Open:** clear it in every reset (needs Full Disk Access for VS Code), or rotate unused fonts.
- **Decision** (Sri Satya Vinay Venneti): for font smoke tests, start runs directly with the fonts given, without pre-verifying or applying them.
- **Smoke `smoke5`** (fonts chosen by Sri Satya Vinay Venneti, one per setting, none used before; smoke-only tasks marked `extra: true`, so they are not in the main plan): **3/3 succeeded; spent $0.1866** (total so far about $1.21; smoke4's partial spend is not counted here).

  | Run | Calls (core) | Agent s | Cost | Route |
  |---|---|---|---|---|
  | S1, PT Mono | 9 (6) | 49.6 | $0.063 | Cmd+A; opened Font family; 4 scrolls of the menu; clicked PT Mono |
  | S2, PT Sans | 9 (6) | 50.7 | $0.070 | same route: 4 scrolls, then click |
  | S3, PT Sans Narrow | **6 (3)** | **37.4** | **$0.054** | Cmd+A; `further_query [82]`; **`visit [{"id": 277}]`**; FINISH |

  - The checkers read `PTMono-Regular`, `PTSans-Regular` and `PTSans-Narrow` on all 4 paragraphs. Walkthrough: `results/smoke5/WALKTHROUGH.md`.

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
| 2026-12-01 | Crawl rules: blocklist `Save.*`/`Print.*`/row-column reference tabs; insert-gallery thumbnails recorded, not opened; collapse the font list; Cmd+Z limit 4. Coverage is reported both overall and excluding rule-excluded controls | Sri Satya Vinay Venneti |
| 2026-12-01 | Mac time: keep 2 repeats and cut tasks (about 8 of 12); final list set at the pilot gate | Sri Satya Vinay Venneti |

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
