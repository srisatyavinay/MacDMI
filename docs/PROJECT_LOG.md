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
- **Task set review** (Sri Satya Vinay Venneti: "go through OSWorld-W tasks and create similar ones"; 3 h of runs allowed; tasks to be reviewed before deciding):
  - The paper used **27 OSWorld-W single-app tasks** (9 Word, 11 Excel, 7 PowerPoint), each **run 3 times**, with a 30-step cap; it left out the multi-app subset.
  - Fetched the 27 task definitions from `nice-mee/WindowsAgentArena` (branch `osworld`) into `docs/reference/osworld_w/` (gitignored). Each opens a real `.docx` / `.xlsx` / `.pptx` from a public Google Drive link, and most evaluators compare against a gold file.
  - The iWork scripting dictionaries cannot read paragraph alignment, line spacing, subscript, strike-through, hidden rows or slide backgrounds. **Proposed:** check by exporting a copy to an Office format after the run, as OSWorld's evaluators do.
  - **Proposal written:** `docs/TASKS_OSWORLD_W.md`. 23 of the 27 tasks are kept (4 Save/Export-panel tasks excluded: the panel is a separate system process, the paper's reason for excluding multi-app tasks). It gives a per-task mapping, a checker for each, and a run plan in priority blocks for about 3 h: pilot, Terra S1+S3 ×2, Terra S2, Luna on 8 tasks; about $12–17. It lists 6 decisions.
  - **Nothing is implemented; awaiting review.**
- **Side-by-side feasibility review** (Sri Satya Vinay Venneti asked how feasible each task is under our code): `docs/TASKS_COMPARISON.md`, checked against the published forests.
  - **Current 12:** all feasible (8 easy and 4 moderate for S3); 3 tested end to end.
  - **Proposed 23:** 9 are hard (W2 single-character subscript, W6 train dedup, E7 exact-hex weekend fill, E8/E10 many-cell edits, P4 image geometry, …), and **5 have no `visit` route today**:
    - E4 Hide Row: in the row-tab menus our rules drop;
    - E5 column reorder;
    - P1 slide background: not crawled;
    - P4 image size fields: no image context crawled;
    - P5 Edit › Duplicate: blocklisted by the `Duplicate` rule meant for File › Duplicate.
  - **Proposed coverage fixes before adoption:** narrow the Duplicate rule; add Keynote image and slide-background contexts; crawl Table › Hide Row in a row-selected context; open the OSWorld inputs in iWork to check import quality.
- **Verification limits** (iWork scripting dictionaries): text exposes only font, size and colour (no alignment, line spacing, baseline, strike-through or capitalization); Numbers has no hidden-row flag; Keynote has no slide background. So 8 of the 23 (W1, W2, W4, W7, W8, E4, P1, P3) would need export-based checks. Installing `python-docx` / `openpyxl` / `python-pptx` was denied by the permission system; the Office files can be read as zip+XML with the standard library instead. The export probe was not run (interrupted).
- **Decision** (Sri Satya Vinay Venneti): take the **faster mixed set**. Synthetic AppleScript starting documents, as before (no OSWorld downloads). Keep the 12 tested tasks and add the OSWorld-W tasks that need no export checker and no new crawl context: W3 Times New Roman, W9 blank page, E2 freeze columns A–B, E3 sort ascending, E9 unique names, E11 drop-down list, P5 duplicate the last two slides, P7 portrait slides. **20 tasks: Pages 6, Numbers 8, Keynote 6.**
- **Decision** (Sri Satya Vinay Venneti): also **crawl Calculator**, at the very end, after everything else.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Discussion record: smoke findings, measurements, task-set choice (Sri Satya Vinay Venneti with Claude Code)
Points from the review discussion that are not in the entries above.
- **How the pipeline works** (explained on request):
  - Per run: HostAgent assigns → AppAgent acts → AppAgent reports FINISH with no action → HostAgent verifies → AppleScript checker. Ideally 4 calls (1 core step); cap 30. A screenshot goes with every call.
  - HostAgent vs AppAgent: the HostAgent plans and verifies, has no actions, gets a small prompt, and is nearly identical across settings. The AppAgent acts and is where S1, S2 and S3 differ.
  - The navigation forest is only in the **AppAgent system prompt** of S2 and S3 (heading `## Navigation forest of <app>`), never for the HostAgent.
  - **The output schema is the same in all three settings by design** (UFO2's AppAgent JSON). The settings differ only in prompt content and in which `Function` values are allowed; S1 and S2 get `TURN_REJECTED` for DMI functions.
  - **The screenshots are labelled by our code** from the Accessibility tree (no person or model), as in the paper §5.1 ("labels are alphabetic").
- **Whether the agents use the forest:**
  - In S3, yes: `visit` names forest ids, and the executor presses the controls through AX, not by label or coordinates. Examples: smoke1 `visit [348]` (Bold), smoke3 `visit [1567, entry_ref 7]`, smoke3b/5 `further_query [82]` → `visit`.
  - S2's forest is reference knowledge only; its actions are always label clicks.
  - Single-step tasks with the target on screen cannot show the difference, so deep-navigation tasks are needed.
- **Measured per-run cost and time** (10 final-harness smoke runs: smoke3, smoke3b, smoke5):

  | | Calls | Input tokens (cached) | Output (reasoning) | Cost | Wall time |
  |---|---|---|---|---|---|
  | S1 | 7.3 | 42K (5K) | 689 (79) | $0.051 | ~50 s |
  | S2 | 6.3 | 126K (81K) | 548 (40) | $0.063 | ~44 s |
  | S3 | 7.2 | 149K (95K) | 758 (161) | $0.076 | ~44 s |

  - Mean wall time 44 s per run (max 70 s), about 90% of it LLM latency; setup about 4 s. The plan had assumed about 3 min.
  - At "medium" effort, Terra used very little reasoning (about 0–170 reasoning tokens per run).
- **Smoke3 per-setting averages** (2 tasks; n=1 per cell; not results, shown on request):

  | | Success | Calls | Core | Agent time | Cost |
  |---|---|---|---|---|---|
  | S1 | 2/2 | 6.5 | 3.5 | 43.9 s | $0.044 |
  | S2 | 2/2 | 5.0 | 2.0 | 32.9 s | $0.060 |
  | S3 | 2/2 | 6.5 | 3.5 | 31.2 s | $0.079 |

  - S3's Courier run in smoke3 was handicapped by the `further_query` truncation bug, fixed since.
  - In smoke5, with unused fonts, S3 took 3 core steps against 6 for S1 and S2.
- **The paper's protocol:** 27 OSWorld-W single-app tasks (9 Word, 11 Excel, 7 PowerPoint), each run 3 times per configuration, 30-step cap; the multi-app tasks are excluded because they exercise OS controls.
- **Task-set options considered:**
  1. All 23 OSWorld-W adaptations. Needs export-based checkers, real-file fixtures and 3 new crawl contexts; about half a day of code and 1.5 h of Mac time. **Not chosen.**
  2. Synthetic AppleScript fixtures for the 23. 8 tasks still need export-based verification. **Not chosen.**
  3. **Mixed set** (chosen): the 12 tested tasks plus 8 OSWorld-W tasks checkable with AppleScript.
- **Mac-time allowance:** 4 h from the smoke tests on (Sri Satya Vinay Venneti); later, about **3 h for the evaluation runs** ("we can increase some numbers").
- **API key:** the second key works, with a credit limit of **$50**. Lowering it to the agreed $30 is suggested; the runner still stops at $27. Spent so far: about $1.2 (smoke1–5; smoke4's partial spend is not itemized).

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Mixed task set of 20, recent-fonts reset, Calculator support (Sri Satya Vinay Venneti with Claude Code)
Sri Satya Vinay Venneti asked to do everything without further questions, logging every choice here; added $25 of OpenRouter credit and granted Full Disk Access to VS Code.
- **What:**
  - **8 tasks adapted from OSWorld-W** (`tasks/iwork.yaml`, marked `osworld: <id>`), with the original instruction word for word (ids and wording checked against `docs/reference/osworld_w/*.json`) and a synthetic AppleScript starting document. The task set is now 20 (Pages 6, Numbers 8, Keynote 6):

    | Task | OSWorld-W | Start document | Checker (AppleScript) |
    |---|---|---|---|
    | `pages_font_times` | W3 `0e763496` | the Pages fixture (4 paragraphs) | every paragraph's font contains `TimesNewRoman` |
    | `pages_blank_page` | W9 `ecc2413d` | the Pages fixture, setup exits Screen View | `count of pages` = 2, page 2's body text is empty, page 1 keeps the text |
    | `numbers_freeze_ab` | E2 `4188d3a4` | 5 people × Name, Region, Q1–Q4 | header column count = 2, header columns frozen |
    | `numbers_sort_amount` | E3 `51b11269` | Order, Customer, Amount (5 records) | customers in ascending amount order |
    | `numbers_unique_names` | E9 `abed40dc` | "Names with duplicates" (6 names), empty "Unique Names" | B2:B7 = Alice, Bob, Carol, Dave, empty, empty |
    | `numbers_popup` | E11 `ecb0df7a` | Student, Score, Pass/Fail/Held (4 rows) | C2:C5 format = pop up menu, values kept |
    | `keynote_duplicate_last2` | P5 `9ec204e4` | 4 slides: Intro, Plan, Results, Thanks | 6 slides; titles are the same multiset as the gold (any order of the copies) |
    | `keynote_portrait` | P7 `ce88f674` | the Keynote fixture (1024×768) | width < height |
  - **A task can have its own `fixture`**, which replaces its app's (`tasks.fixture_of`); the walkthrough now prints the task's fixture (it showed the crawl fixture before). New check op `same_items`.
  - **Recent fonts are cleared at every reset** (`env.clear_recent_fonts`, run while the app is quit): `defaults delete <bundle> TSWPFontRecentFontNames`. The list lives in `~/Library/Containers/com.apple.<App>/Data/Library/Preferences/com.apple.<App>.plist` (Pages 16 held PT Sans Narrow, PT Sans, PT Mono, … from the smoke tests). A failure other than "key not found" raises.
  - **Setup step `press` with `menu: true`** finds a menu-bar item without opening its menu.
  - **Runner plans:** `main` is now 116 runs in priority blocks: Terra S1+S3 rep 0 (40) → rep 1 (40) → Terra S2 (20) → Luna S1+S3 on 8 tasks (16). `SMALL_TASKS` (Luna) = pages_bold_title, pages_size_24, pages_font_times, numbers_currency, numbers_freeze_ab, numbers_sort_amount, keynote_dissolve, keynote_duplicate_last2. `pilot` = one new task per app: `pages_blank_page` and `numbers_popup` (Terra S1, S3), `keynote_duplicate_last2` (Luna S1, S3).
  - **Calculator support** (RQ1 crawl only): `configs/apps/calculator.yaml` (Calculator 12.0, `com.apple.calculator`; contexts basic, scientific, programmer, each selected through the View menu; collapse Decimal Places); `env.fresh` with no fixture just relaunches the app and applies the context steps; `build`/`stability` accept `calculator`; the analysis crawl tables read each app's version from its config and include Calculator once crawled.
- **Findings:**
  - **Correction (my earlier claim):** P5 did *not* need a path-aware Duplicate rule or a menu refresh. In all three apps, Edit › Duplicate is exposed as **"Duplicate Selection"**, which the `Duplicate` rule never matched; it is in every core forest (Keynote id 287). Only File › Duplicate is blocked, as intended. No rule change was made.
  - **Pages opens new documents in Screen View** (`TPOpenNewBasicDocumentsInScreenView = true` in the user's Pages preferences; the View menu shows "Exit Screen View"). Screen View has no pages: Insert › Page Break and Add Page are disabled and AppleScript's `pages` is empty. All crawls and smoke runs so far ran in Screen View; the forest still holds Page Break and Add Page (both in the core). W9's setup therefore exits Screen View; the other Pages tasks are unchanged.
  - **Insert › Page Break types character id 5** into the body text. Setting that character through AppleScript does not make a page, so W9's verification solution uses the GUI (insertion point at the end of the body, then Insert › Page Break with its menu opened, since closed-menu items report stale `AXEnabled`).
  - **Keynote:** AppleScript `duplicate` puts the copy at the end; the White theme opens at 1024×768. In Numbers, header columns are frozen by default, so E2 comes down to making A and B header columns.
  - **P7 has no `visit` route (RQ1 coverage finding):** the Document inspector's slide-size popup (`(_NS:250)|PopUpButton|Document formatter/…`, "Choose a slide size (aspect ratio) or set a custom size.") was observed in the Keynote crawl but never probed, so its items ("Standard (4:3)", "Widescreen (16:9)", "Custom Slide Size…", seen live) are not in the forest. Not re-crawled (about 25 min of Mac time); S3 falls back to the GUI on P7, and this counts as topology coverage data.
- **Files:** `tasks/iwork.yaml`, `src/macdmi/env.py`, `src/macdmi/eval/{tasks,checks,runner,analysis}.py`, `src/macdmi/model/{build,stability}.py`, `configs/apps/calculator.yaml`, `scripts/{verify_checkers,walkthrough}.py`.
- **Verified:**
  - `scripts/verify_checkers.py` on all 20 tasks: every checker fails on the untouched fixture and passes when solved (after fixing the P5 and W9 solutions as above).
  - After the verification runs, `defaults read com.apple.Pages TSWPFontRecentFontNames` reports no key.
  - `pytest`: 44 passed; `analysis --crawl-only` renders.
- **Open:** pilot, then the main sweep, stability, failure labels, report, Calculator crawl.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Pilot, main sweep start, menus closed before checks (Claude Code)
- **Pilot** (`results/pilot1`, plan `pilot`): **6/6 succeeded**, 25–40 s per run plus 2–7 s of setup, **$0.20**. The agents did the work themselves: S1 clicked Add Page; S3 used `visit` on Add Page (612), on Pop-Up Menu (1965, with `entry_ref_id` [6]) and on Duplicate Selection (287). In Keynote, `select_controls` on slide-navigator rows returned VERIFY_FAILED twice (the selection did not read back); Luna then fell back to click plus Shift+Down.
- **Pilot gate:** runs took well under the 1–1.3 min estimate, so `main` gained a fifth block: a **third repeat of Terra S1+S3** (the paper's 3 repeats), run last. That makes 156 runs: Terra S1+S3 ×3 (120), Terra S2 (20), Luna S1+S3 on 8 tasks (16).
- **Main sweep `main1` started 05:14.** After 29 runs (28 successes), `numbers_freeze_ab__s1__terra__r0` failed only because its checker timed out: the agent finished with a menu open, which blocks AppleScript.
  - **Fix:** the runner now closes menus and popovers before checking (`runner.close_menus`, at most 3 Escapes, recorded per run as `menus_closed_before_check`). An open menu changes nothing in the document, and OSWorld's post-config also activates and saves the window before evaluating. Sheets are left open, since Escape would cancel their unapplied changes; a sheet left open still fails the check.
  - The sweep was stopped and resumed. Both affected attempts are kept but **excluded** and re-run: `__checkblocked1` (end status CHECK_BLOCKED) and the run in progress when the sweep stopped, `__killed1` (KILLED). Their spend stays in the sweep budget.
- **T1 manual effort:** `manual_effort.csv` had no rows for the iWork crawls; their person-time was never measured and is not reconstructed. T1 now shows a countable proxy, **Config items** (the app's contexts, their setup steps and collapse entries, plus the shared blocklist, excluded-submenu, leaf-window and gallery rules), and "not timed" for Manual h when there are no rows.
- **Files:** `src/macdmi/eval/{runner,analysis}.py`, `docs/OS_DIFFERENCES.md` (§6: OSWorld-W adaptation facts, recent fonts, Calculator), `docs/results/manual_effort.csv` (Calculator row).
- **Verified:** `pytest` 44 passed; `analysis pilot1` renders every section.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Main sweep done, failure labels, stability, report (Claude Code)
- **Main sweep `main1`:** all 156 runs completed (05:14–06:47), **$5.74** (937 calls); $7.22 on the key in total. Results are in `docs/RESULTS.md` and the generated `docs/results/main1/report.md` (copied from `results/report_main1/`, with figures and `failure_labels.csv`).
  - Terra: S1 60/60, S2 20/20, S3 59/60. Luna: S1 8/8, S3 7/8.
  - One malformed API response (JSONDecodeError in the OpenAI SDK; `pages_size_24__s1__luna__r0`) was set aside as `__harness1` (excluded) and re-run; it succeeded.
- **Failure labels:** the judge (Luna) labelled the 2 agent failures mechanism/navigation. On review (Claude Code), both are **policy/control semantics**: "Freeze Header Columns" is a checkmarked menu item that is on by default, and the S3 agents `visit`ed it, which turned freezing off. The forest carries no menu-item state. Labeller is "Claude Code (review; human confirmation pending)"; the 3 excluded attempts are labelled harness.
- **Analysis changes:**
  - T5/F3 leave harness rows out and list them separately; a label counts as confirmed only if the reviewer did not mark it pending.
  - T3 shows S2 as Interface GUI-only with Knowledge Nav.forest, as in the paper.
  - E1 picks a GUI+DMI run that used `visit` (largest step saving).
  - T6 adds the share of S3 runs that called `visit` (Terra 77%, Luna 50%).
- **Stability (RQ1),** `stability/<app>/<condition>/`, 20 core leaves per app:
  - IDs are 100% unchanged under relaunch and resize; under French, 69.6% (Pages), 78.8% (Numbers) and 87.2% (Keynote) survive.
  - Replay after a plain relaunch reached 12/20, 15/20 and 13/20. The misses are paths recorded through incidental reveals during the crawl (e.g. "Drop Cap Preset › 3 lines › Page 1", "Edit › Find › Find… › Previous › Fill preset picker"), not ID drift. In French, replay reached 5/20, 3/20 and 6/20 (name matching).
  - **Fixes during the runs:**
    - The Keynote fixture now selects its theme by id (`theme id "Application/White/Standard"`), because the name is localized and the French condition failed with "Can't get theme "White"".
    - The first Pages run died when Pages was found not running after a relaunch (the earlier unexplained Pages exits). Its re-run completed.
  - After the French runs, every iWork app was quit; there is no per-app `AppleLanguages` override, and the system languages are en-US first (Sri Satya Vinay Venneti asked to switch back to English; the French UI only applied to those launches).
- **Calculator crawl cancelled** (decision below). Its support code and config remain.
- **Files:** `src/macdmi/env.py` (Keynote theme id), `src/macdmi/eval/analysis.py`, `docs/RESULTS.md`, `docs/results/main1/*`, `docs/results/crawl_summary.md`.
- **Verified:** `pytest` 44 passed; `analysis main1` and `--crawl-only` render every section.
- **Open:**
  - A person must confirm the 2 failure labels (`human_category`, `labeller` in `docs/results/main1/failure_labels.csv`, then re-run the analysis).
  - Commit when asked.
  - Optional: Calculator crawl; a Keynote document-inspector context so P7 gets a `visit` route; menu-item state (checkmarks) in the forest or the `visit` result.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Related macOS benchmarks: iWork tasks, start states, checkers (Claude Code)
- **Why:** Sri Satya Vinay Venneti asked whether our 20 tasks can be called a mini iWork benchmark, and how they compare with macOSWorld, MacArena and MacAgentBench.
- **Method:** shallow clones of `showlab/macosworld`, `MacPaw/MacArena` and `JetAstra/MacAgentBench` (scratchpad, not in the repo). Each task was classified by the app its grading command or evaluator reads.
- **Findings:**
  - **macOSWorld** (NeurIPS 2025, 202 tasks, 5 languages): 19 single-app iWork tasks in `productivity` (Pages 5, Numbers 9, Keynote 5), plus 14 multi-app and 3 safety tasks that touch iWork.
    - Start state: VM snapshot (AMI) plus a `pre_command` that quits the apps and opens a built-in template by AppleScript (`make new document with properties {document template:template "Essay"}`), sometimes setting text. No starter files.
    - Checking: deterministic `osascript`/shell `grading_command`s (e.g. body text, a cell value, `count of slides`, width/height for 4:3, file existence for save tasks); no model judge.
    - Task kinds: fill template fields, fix a cell value, name a table, create tables, header rows, slides, 4:3 aspect ratio, zoom, save-as.
  - **MacArena** (ICML 2026, 421 tasks): its iWork tasks are the macOSWorld ones (ported) plus 4 native ones (Pages 1, Numbers 1, Keynote 2) that start from a blank desktop and are checked by file existence, `strings`/unzip-and-grep and `osascript`; no LLM judge.
  - **MacAgentBench** (676 tasks, 25 apps): single-app folders `tasks/pages` (28), `tasks/numbers` (20), `tasks/keynote` (32), i.e. 7, 5 and 8 task kinds × 4 variants.
    - Start state: launch the app, sometimes create content programmatically (`pages_init_content`, `numbers_init_table`); no starter files.
    - Checking: rule-based Python evaluators that run `osascript` over SSH (`evaluators/getter/{pages,numbers,keynote}.py`).
    - Task kinds: create from a template, font colour, font, tables, find and replace, shapes (position and size), a page break, merge cells, cell background colour, image and text-box insertion, skip a slide.
- **Assessment:**
  - Our design (AppleScript-built start document, `osascript` state checkers, each verified to fail before and pass after) is the same methodology as macOSWorld and MacAgentBench, so the 20 tasks can be presented as a small iWork task suite / mini benchmark, with its limits (20 tasks, near-ceiling success, host Mac rather than a VM snapshot, English only).
  - Our task content overlaps with theirs in kind (font changes, page break, new slide, slide size, cell values, header rows). Ours checks more formatting state (font, size, colour, number format, sort order, header freeze, pop-up format, transition, slide size).
  - **Not "inspired by":** the tasks were designed from OSWorld-W (the DMI paper's benchmark) and by hand, before these benchmarks were consulted. The accurate framing is that they follow the same methodology and overlap in coverage, cited as related work.
- **Files:** none in the repo (research only).

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Project report as a research paper (Claude Code, academic-paper skill)
- **What:** a 6-page research paper, `paper/macdmi.tex` → `paper/macdmi.pdf` (acmart `sigconf`, IEEE-style references, compiled with tectonic), written with the academic-paper skill in `full` mode.
  - **Paper Configuration Record,** confirmed by Sri Satya Vinay Venneti: IMRaD systems paper; IEEE citations; LaTeX and PDF; English, English-only abstract; authors Dsouza, Singh, Khanna, Venneti; no funding; strict citation verification; **under 8 pages** (the user's change).
  - **Outline** approved: Introduction, Background, Design, iWork-20, Methodology, Results (RQ1–RQ3), Discussion, Related work, Conclusion, Statements.
- **Generated outputs:** `src/macdmi/eval/paper_outputs.py` (`analysis ... --paper DIR`) writes the paper's 4 vector figures (stability, steps and cost, tokens by prompt section, per-task core steps), 4 booktabs tables (tasks, build, main results, overhead) and `numbers.tex` (macros for every number quoted in the text, including ranges, standard deviations and the cost premium). The paper `\input`s them; no result is typed by hand.
- **References:** 17 entries, each checked against its arXiv abstract page or the DMI paper's published reference list. The NeurIPS volume number in the DMI bibliography (38 for 2024) was dropped as doubtful. All citations resolve and all entries are cited.
- **Self-review (skill Phase 6):**
  - unsupported "within run-to-run variation" replaced by the step standard deviations, with differences called indicative;
  - a claim about DMI's advantage reworded as our expectation;
  - typed numeric ranges replaced by generated macros;
  - layout fixed (task and main tables legible, mapping table within the column).
- **Content choices (Claude Code):**
  - Statements give CRediT roles only where the log supports them (A. Dsouza: initial scaffold and DMI core; S. S. V. Venneti: the rest); the roles of A. Singh and S. Khanna are marked "to be completed by the authors".
  - The AI-use statement names Claude Code.
  - The failure labels are stated as not yet confirmed by a second person.
- **Verified:** `tectonic macdmi.tex` builds without undefined references (6 pages); `pytest` passes.
- **Open:**
  - authors to fill in the CRediT roles of Singh and Khanna, and to confirm the two failure labels;
  - commit when asked.

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Course poster, 30 × 40 in (Claude Code, pptx skill)
- **What:** `paper/poster/macdmi_poster.pptx`, with a PDF export `macdmi_poster.pdf`, built by `paper/poster/build_poster.py` from the course template.
  - The template is `paper/poster/template.pptx`, from `github.com/mosharaf/cse585` `Resources/poster.pptx`. It is already 30 × 40 in (27,432,000 × 36,576,000 EMU), the easel size.
  - The template's header band, U-M logo and footer bar are kept. Title, team and footer are replaced; the footer now reads "CSE 585: Advanced Scalable Systems for Agentic AI · Fall 2026", the course name in the repository README (the template said EECS 598 004).
  - Eight numbered panels: Abstract, Problem, Motivation (DMI's Office results with RQ1–RQ3), iWork-20 benchmark, Solution: MacDMI (offline and online pipeline diagram plus macOS engineering), Results RQ2 (stat callouts and the steps/cost figure), RQ1 topology and RQ3 failures (stability figure and executor stats), Next steps with a one-line takeaway. A reference line for DMI sits at the bottom.
- **Data:** every number is read from `paper/generated/numbers.tex` and every plot is a 4,200-px PNG of `paper/generated/figures/*.pdf`, the paper's log-generated outputs. The plots are therefore images rather than native PowerPoint charts, so poster and paper cannot disagree.
- **Design:** the template's Gill Sans, Michigan blue (`00274C`) and maize (`FFCB05`); white rounded panels on the template's grey; body text 24–28 pt, headings 44 pt.
- **QA:**
  - rendered through Keynote → PDF → PNG (LibreOffice is not installed), across four iterations: title clear of the logo, team names on one line, enlarged body text, rebalanced panels, no clipped text;
  - structural check with the standard library: all XML well-formed, all relationship targets present, 92 unique shape ids, no leftover placeholder text. The pptx skill's `validate.py` needs `defusedxml`, which is not installed, and installing packages was refused earlier.
- **Files:** `paper/poster/{build_poster.py,template.pptx,macdmi_poster.pptx,macdmi_poster.pdf}`, `CLAUDE.md` (build command).

### 2026-12-01 · uncommitted (`feature/macdmi-full`) · Paper and poster revised against the project proposal (Claude Code, academic-paper revision mode)
- **Why:** Sri Satya Vinay Venneti asked whether the report covers every aspect of `docs/CSE585_Project_Proposal.pdf`, to revise it in revision mode, to update the poster accordingly, and to put the authors in the order Venneti, Dsouza, Khanna, Singh.
- **Coverage check:** each proposal item compared with the paper and the poster.
  - **Already covered:** RQ1–RQ3 as worded; the coverage and build-cost measurement; the controlled comparison with failure analysis; stable identifiers, the offline crawler and structured failures; tiered tasks with automatic checks, drawn from benchmarks and repeated; every metric listed.
  - **Gaps fixed:**
    1. The proposal's first contribution, an open-source declarative interface exposed over MCP, was missing.
    2. DMI's exact results (success 44.4% → 74.1% on 27 Office tasks, steps 8.16 → 4.61; the forest-only ablation did not help) were missing.
    3. The macOS gap (screenshot-based benchmarks, imperative macOS MCP servers) and the proposal's references GUIrilla, mcp-server-macos-use and the MCP specification were missing.
    4. That one `visit` can declare several targets was not stated.
    5. Deviations from the proposal were not stated: the S1 baseline is screenshot plus tree (UFO2) rather than tree-only; the optional S0 was not run; crawls ran on the evaluation Mac rather than an isolated environment (safety from the blocklist and rebuilt fixtures); the scope narrowed to iWork; manual effort is reported as configuration counts.
- **MCP server verified** before claiming it: an MCP stdio client against `python -m macdmi.server pages` listed 11 tools (`get_topology`, `further_query`, `visit`, `observe`, seven declarations), and `get_topology` returned the core topology (54,017 characters). `visit` over MCP needs a live app and was not exercised; the paper says the evaluation used the same executor in-process.
- **DMI figures** checked in `docs/Windows_DMI.pdf` (§5): success 44.4% → 74.1%, steps 8.16 → 4.61 (−43.5%), normalized steps GUI-only 7.94 vs. forest-only ablation 8.58.
- **New references,** verified on arXiv and GitHub:
  - GUIrilla (Garkot, Shamrai, Synytsia, Hirna; arXiv:2510.16051; 3rd DATA-FM Workshop at ICLR 2026);
  - `mediar-ai/mcp-server-macos-use` (Swift MCP server; coordinate clicks, typing and key presses over accessibility);
  - the MCP specification (2026-07-28, cited as such; the page itself names no document title).
- **Paper (`paper/macdmi.tex`):** 11 targeted edits; text outside them is unchanged.
  - Author order Venneti, Dsouza, Khanna, Singh, each with the University of Michigan affiliation and the proposal's e-mail address.
  - MCP added to the abstract, contribution (1), a design paragraph and the data statement.
  - DMI's figures, the macOS gap, multi-target `visit`, a "Relation to the proposal" paragraph in Methodology, GUIrilla and the MCP servers in related work, and CRediT names in the new order.
  - The abstract's numbers are unchanged. 20 citations, all resolved; 7 pages (limit 8).
- **Poster (`paper/poster/`):**
  - author order changed;
  - Problem gains "macOS MCP servers still expose only imperative clicks, typing and key presses";
  - the abstract and Solution panel mention the MCP release (11 tools);
  - Motivation shows 44→74% success and −43.5% steps with "the forest alone did not help".
  - Re-rendered through Keynote: no overflow.
- **Note:** "slides" in the request was taken to mean the report; the project has no slide deck.
- **Verified:** `tectonic` build clean; all citations resolve; poster renders; `pytest` unaffected (no code changes).

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Offline BM25 recall check for a possible S4 (retrieved topology) (Claude Code)
- **What:** exploratory analysis of `main1` only; no code in `src/`, no Mac time, $0.
  - Idea under discussion (not decided): S4 = GUI+DMI where the AppAgent gets the top-k retrieved forest controls instead of the whole core topology. Motivation: S3's per-call latency is 0.4 s higher than S1's (31K vs 6K prompt tokens), which cancels the 0.2 calls it saves, so Terra S3 is no faster (29.7 s vs 29.6 s per successful run).
  - Check: a BM25 index over each app's full forest (one document per node: name ×2, description, up to 8 ancestor names; camel-case split, light suffix stemming). Ground truth: the 20 (task, control) pairs that S3 runs `visit`ed successfully (14 tasks; the other 6 tasks had no successful `visit`). Queries: the raw task instruction, and the first HostAgent `CurrentSubtask` of each S3 run.
- **Result:** recall@5/10/20/50 = 55/65/65/75% (instruction) and 58/75/80/82% (subtask). The HostAgent's rewording helps; for example "set my slides upright instead of sideways" misses, while its subtask ("slide size to portrait") ranks the target first.
  - Misses at k=20: one real synonym gap ("drop down list" vs Numbers' "Pop-Up Menu", rank about 200); two unnamed "2" items for the header-column count (ranks 8–51); "Select All", a helper step not named in the instruction; and Keynote's "Document" tab (P7 has no `visit` route anyway).
- **Caveats:** a small sample, and the ground truth is biased towards controls that S3 agents found in the core topology.
- **Files:** `docs/PROJECT_LOG.md` only. The script is in the session scratchpad (`bm25_recall.py`), not in the repo. The numbers are exploratory and are not in the report.
- **Verified:** script run on `results/main1`; output reviewed by hand.
- **Open:**
  - Decide whether to build S4: retriever (BM25 / embeddings / hybrid), retrieval mode (pre-retrieval ± `search_controls`), k, and sweep size.
  - If S4 goes into the report, move the recall check into `macdmi.eval.analysis`.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · S4 (GUI+DMI with a retrieved forest slice) built; smoke batch blocked on Full Disk Access (Claude Code)
- **What:** a fourth interface, S4. It is our extension, not the paper's design.
  - The AppAgent gets the forest controls retrieved for each assigned sub-task (top 20), instead of the core topology. It also gets a `search_controls(query)` action (10 hits per call). `visit`, `further_query`, the state/observation APIs and the GUI slow path are as in S3.
  - Hits are shown with the ids of their path nodes, plus `entry_ref_id` for controls in shared subtrees, following the paper's §3.3 argument against a flat list of controls.
  - Every query's hits stay in the prompt for the whole run, deduplicated. Retrievals are logged to `retrievals.jsonl`. Embedding cost is added to the run's cost and the sweep budget.
- **Retriever:** `openai/text-embedding-3-small` through OpenRouter, provider pinned, no fallbacks (user decision). Vectors are cached per app in `.cache/embeddings/` (gitignored); indexing all three apps cost about $0.002. Index: every functional control of the full forest (leaves and CheckBox toggles, the executor's own rule), blocklist excluded: 1,629 (Pages), 1,880 (Numbers), 1,870 (Keynote).
  - Ranking: **hybrid**. Cosine similarity of the embeddings is fused with BM25 by reciprocal rank fusion (k=60).
  - Reason: the offline recall check on the 20 controls that S3 visited in `main1` (subtask query, recall@10/20) gave dense alone 54/65%, BM25 alone 71/75% and hybrid 78/79%. Control documents are a few words long; dense alone ranked "Duplicate Selection" outside the top 200 for "duplicate the last two slides" (hybrid: rank 5–10).
  - No method finds "Pop-Up Menu" for "drop down list" (rank > 150), so that case depends on the agent re-querying with `search_controls`.
- **Prompt (S4 v1):** S3's prompt with the core topology replaced by a "retrieved" knowledge section. It says the list is partial and ranked by similarity, that the agent must read names and paths before choosing, and that it should search with the app's own words or `further_query` a path node. S1–S3 prompts were checked byte-identical to `main1`: same `prompts_sha` 93037461ddd6ec6b.
- **Smoke plan `s4smoke` (user go-ahead):** S1, S3 and S4 interleaved per task, so that latency is compared under the same API conditions. Terra on 8 tasks (including `numbers_popup` and `pages_blank_page`, the retrieval stress cases) and Luna on 4: 36 runs, about $1.2 and about 25 min of Mac time.
- **Blocked:** the $0 dry run failed at reset. `env.clear_recent_fonts` cannot write the Pages container ("Operation not permitted"), so Full Disk Access for the Claude Code host (VS Code) is missing again. Accessibility and Screen Recording are fine. Per the no-bypass rule nothing was skipped. The failed dry-run folder was removed so the run ids are not treated as done.
- **Files:** `src/macdmi/runtime/retrieve.py` (new); `src/macdmi/agent/{prompts,actions,agents}.py`; `src/macdmi/eval/{runner,analysis}.py` (S4 label, colour = dataviz slot 4 `#f2a600`, validated); `tests/test_runtime.py` (3 new tests); `.gitignore` (`.cache/`).
- **Verified:** `pytest` 47 passed. S1–S3 prompt identity was checked against `HEAD`. Recall scripts are in the session scratchpad.
- **Open:** restore Full Disk Access, run the dry run, then `--plan s4smoke --sweep s4smoke1`. Then check the S4 trajectories and refine the S4 prompt (v2) with general rules only, not task-specific hints, and record v1 vs v2 separately.
- **Later (2026-12-02):** Full Disk Access was restored. The `s4smoke` plan stays in code but was not run; it was superseded by the multi-surface Numbers smoke below.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Prompt v2, multi-surface Numbers tasks, smoke `numbers_ms1` (S1 vs S4) (Claude Code)
- **Why:** on main1 the tasks are too shallow for DMI to save steps (Terra core steps 2.95 → 2.73). The paper's "8 → 4" is total calls including the fixed 3-call overhead; in core steps it is 4.94 → 1.60 (Fig. 5b).
  - The upstream repo shows a second gap: our port left out upstream's 10 AppAgent in-context examples and most of the per-app `visit` rules (OS_DIFFERENCES §4c).
  - Nothing else in upstream reduces steps: `RAG_*` is all `False`, and action sequences are on in both settings, as in ours.
- **What:**
  - **Prompt v2** (`--prompts v2`): `APP_EXAMPLES` for all settings, translated to macOS and generic apps; `VISIT_RULES_UPSTREAM` for S3/S4. v1 is unchanged and tested to keep main1's prompts sha. Runs record `prompt_version`, and resuming a sweep with other prompts is refused.
  - **6 multi-surface Numbers tasks** (`numbers_ms_*`, `extra`, shared fixture; target pre-selected; no colours; 3–4 checks each). `scripts/verify_checkers.py` now also requires each check of a multi-surface task to fail on the fixture on its own. New check op `all_num_eq`.
  - **Plan `numbers_ms`:** S1 and S4 × Terra and Luna × 1 = 24 runs.
- **Verified:**
  - `pytest` 49 passed.
  - `verify_checkers.py` OK for all six: every sub-check fails on the fixture, and all pass after the AppleScript solution.
  - Dry run OK ($0; folder removed).
  - Sweep `numbers_ms1`: 24 runs, $0.97, no harness errors. The OpenRouter key is now a new key with a $10 limit.
- **Results** (`results/report_numbers_ms1/report.md`):
  - SR: Terra 6/6 in both S1 and S4. Luna 5/6 in both (S1 failed `mixed`, S4 failed `header`).
  - Normalized core steps: Terra 5.50 (S1) vs 5.33 (S4); Luna 5.50 vs 9.00. The new tasks are as deep as the paper's for GUI-only (5.5 vs 4.94 core), but S4 did not cut steps.
  - One-shot: `layout` (4 calls vs 9 in S1, both models): three popup items declared in one `visit`, the paper's pattern.
  - Time per successful run: Terra 40.7 s (S1) vs 58.1 s (S4). Latency per AppAgent call 3.8 vs 5.6 s (Luna 2.75 vs 4.9 s), with reasoning tokens 16 vs 31 (Luna 62 vs 244). The DMI choice costs deliberation; the prompt is only 9.1K vs 11.9K tokens.
- **Why S4 did not cut steps (from the trajectories):**
  1. **Forest error: incidental-reveal path through the toolbar's Text button** (RQ1). The Text-inspector controls (`Font size` 286, `italic` 290, `centered` 385, …) also sit under `Text(Button)_229`, the toolbar button that *inserts a text box*. The crawl recorded them as its children because the click revealed the Text inspector. Visiting 286 therefore inserts a text box and formats it, not the cells. This caused Terra `percent` (12 calls: delete the text box, reselect) and Luna `price` (28 calls: lost selection, repeated). The correct path is `Text(RadioButton)_7 > Font size_1565`.
  2. **Retrieval misses multi-intent sub-tasks.** For every task with a font size, "Font size" was not in the top 20 for the sub-task query: the other facets (bold, align, format) fill the list. Each run then spent one `search_controls` call (8 of 12 S4 runs searched). After that it ranked 1–2.
  3. **"Inspect before toggling"** (upstream's toggle rule): S4 agents often spend a call opening the Text tab to read toggle states before visiting.
  4. **Task wording:** "add one footer row" is ambiguous. Footer count 1 turns the last data row into a footer, so Terra (S1 and S4) undid it and added a 7th row (13–14 calls). The check (footer row count = 1) passes either way.
- **Files:** `src/macdmi/agent/{prompts,agents}.py`, `src/macdmi/eval/{runner,checks}.py`, `scripts/verify_checkers.py`, `tasks/iwork.yaml`, `tests/test_runtime.py`, `docs/OS_DIFFERENCES.md` (§4c).
- **Manual effort (RQ1 note):** the six tasks and their fixture and solutions are hand-written evaluation configuration, not crawl effort.
- **Open (for the user to decide):**
  - Forest fix: treat toolbar insert buttons as leaves, then `build --republish` ($0).
  - Retrieval per clause of the sub-task.
  - Reword the footer tasks.
  - Rerun `numbers_ms` with these fixes.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Inserter rule, per-clause retrieval, footer wording; sweep `numbers_ms2` (Claude Code)
- **Why:** the three causes found in `numbers_ms1` that the user approved fixing ("Go ahead").
- **What:**
  - **Inserter rule (RQ1 crawl fix):** a new key in `configs/apps/common.yaml`, `inserters: [Text, Comment, Pivot Table]`. These are toolbar buttons that insert and select a new object, so whatever appears after the press is that object's inspector. They are now leaves: the crawler records nothing they reveal (`crawl.py`), and `apply_rules` drops their stored children at republish (`build.py`).
    - Only Numbers was republished (`build numbers --republish`, $0, no app).
    - Numbers metrics: UNG edges 1782 → 1731, merge nodes 156 → 116, forest nodes 2101 → 1867, clones 916 → 489, core 1908 → 1449 nodes and 26,575 → 20,551 tokens, coverage 51.6% → 51.4%.
    - Font size, Italic and Wrap text are now reached only through `Text(RadioButton)`.
    - The forest ids changed, so numbers_ms1 ids do not apply to the new forest.
    - Pages (Text 36 / Comment 42 descendants) and Keynote (Text 53) have the same pattern but were **not** republished: their stored topologies stay the ones main1 ran on. `T1` config-item counts now include `inserters`.
    - `manual_effort.csv`: a Numbers "crawl fix" row of 15 min. This is the first timed iWork row, so T1's "Manual h" for Numbers now shows only this fix.
  - **Per-clause retrieval (S4):** `retrieve.clauses()` splits a sub-task at commas, semicolons and "and"/"then"/"also". The whole query and each clause are ranked, and the rankings are merged round-robin into the top k. All are embedded in one call. `retrievals.jsonl` records the clauses.
    - Offline check on the numbers_ms1 first sub-tasks against the republished forest (46 visit targets, $0.0006): recall@20 rose from 65% (whole query) to 78% (per clause).
    - Remaining misses: "18 pt" does not retrieve "Font size"; the Percentage and Number data-format items are also missed.
  - **Task wording:** `numbers_ms_layout` and `numbers_ms_mixed` now say "turn its/the table's last row into a footer row" instead of "add 1/one footer row". The checks are unchanged, so no checker re-verification was needed.
  - **Plan `numbers_ms`:** now S1, S3 and S4 (36 runs). `numbers_ms2` ran with `--settings s1 s4`; S3 can be resumed into the same sweep.
- **Verified:** `pytest` 49 passed (new per-clause assertions); dry run of `numbers_ms_layout` with S1 and S4 OK ($0, folder removed).
- **Sweep `numbers_ms2`** (`--prompts v2 --settings s1 s4`; 24 runs, $0.65, about 25 min of Mac time, no harness errors). Report: `results/report_numbers_ms2/report.md`.
  - SR: 6/6 in every cell.
  - Normalized core steps, S1 → S4: Terra 4.50 → 2.17 (−52%), Luna 5.50 → 3.00 (−45%). In numbers_ms1 they were 5.50 → 5.33 and 5.50 → 9.00. The paper reports 4.94 → 1.60.
  - Total calls per successful run: Terra 7.50 → 5.17, Luna 8.50 → 6.00. Tokens per task: Terra 56.2K → 43.4K, Luna 66.6K → 54.7K.
  - One-shot (4 calls): Terra 2 of 6 (`price`, `layout`), Luna 1 of 6 (`layout`).
  - S4 is still slower per run: Terra 34.4 → 40.7 s, Luna 31.0 → 34.9 s. Latency per AppAgent call rose 3.5 → 5.7 s (Luna 2.6 → 4.1 s), which outweighs the fewer calls.
  - `header` is the only task where S4 needed more calls than S1 (Terra 6 vs 5, Luna 7 vs 5).
  - Font size, Wrap text, italic, centered and bold were all visited through `Text(RadioButton)`; no text box was inserted.
  - 7 of 12 S4 runs still made one `search_controls` call, for exactly the offline misses: "Font size" when the sub-task says "18 pt" (3 runs), and the Percentage/Number data-format items (4 runs).
  - 1 visit failed: Luna left out `entry_ref_id` for Font size 1577, which is in a shared subtree (PARSE_ERROR); the next call recovered.
  - Spend: the new key is at about $1.62 of its $10 limit; about $8.9 in total of $30.
- **Open:**
  - Republish Pages and Keynote with the inserter rule (changes main1's stored topologies).
  - Run S3 on these tasks (resume `numbers_ms2` with `--settings s3`).
  - Enrich the retrieval documents for edit fields and popup items (units, parent popup name) so that "18 pt" finds Font size.
  - Repeats (×3) for variance: with one run per cell, these are smoke-level numbers.
- **Files:** `configs/apps/common.yaml`, `src/macdmi/model/{crawl,build}.py`, `topologies/numbers/16.0/*`, `src/macdmi/runtime/retrieve.py`, `src/macdmi/eval/{runner,analysis}.py`, `tasks/iwork.yaml`, `tests/test_runtime.py`, `docs/results/manual_effort.csv`.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Token totals of `numbers_ms2`, Mac-time accounting, plan for a second evaluation round (Claude Code)
- **Token totals** (`numbers_ms2`, from `runs.jsonl`; prompt plus completion, cached tokens included):
  - Terra: S1 337,452 vs S4 260,244 (−23%).
  - Luna: S1 399,753 vs S4 328,020 (−18%).
  - Both models: 737,205 vs 588,264.
  - S4's retrieval queries added 292 (Terra) and 307 (Luna) embedding tokens. The index had been embedded and cached by the offline recall check.
  - Reasoning tokens rose in S4: Terra 413 → 586, Luna 3,458 → 5,218.
- **Mac time used so far** (from logged data):
  - Crawls 2.7 h (`crawl_seconds`: Pages 35, Numbers 74, Keynote 55 min).
  - All sweeps 2.5 h (`main1` 93 min, `numbers_ms1` 23, `numbers_ms2` 17, smokes and pilot about 20).
  - Stability runs and checker verification were not timed, about 0.5 h.
  - Total about 5.5 h of the 6 h limit.
- **Measured wall time per run** (reset, agent and check): old tasks 36 s (`main1`); complex tasks 39 s (S1) and 43 s (S4) (`numbers_ms2`).
- **`main1` design, for the record:** Terra S1 and S3 ×3 and S2 ×1 on 20 tasks; Luna S1 and S3 ×1 on 8 tasks (no S2).
- **Plan for the second round** (presented 2026-12-02; not started; awaiting the user's choices):
  - Drop `numbers_freeze_ab`. The task is marked in `tasks/iwork.yaml`, the raw runs are kept, and the analysis skips it. RQ3 then has no agent failures left, so the paper, poster and RESULTS text must be revised and the exclusion disclosed.
  - S4 on the 19 remaining old tasks (plan `main_s4`), recommended with prompt v1 and the `main1` forests (the Numbers forest restored from git into `results/topologies_main1/`), so that it is comparable with `main1`.
  - 6 complex tasks each for Pages and Keynote, designed offline against the existing forests (no recrawl) and approved by the user before live checker verification.
  - Republish Pages and Keynote with the inserter rule.
  - Plan `complex`: 18 tasks × S1–S4, reusing the `numbers_ms2` runs as repeat 0. Then tests, dry runs, a pilot of 8 runs, the sweeps, and two separate reports (old tasks; complex tasks).
  - Estimates (15% margin): preparation 0.75 h / $0.5; `main_s4` 0.8 h / $2.4; `complex` A (Terra ×3) 3.8 h / $11.6, B (Terra ×2) 2.8 h / $7.7, C (Terra ×1) 1.7 h / $3.7.
  - Needs a new Mac allowance; option B also needs the OpenRouter key limit raised ($8.4 left on the current key).
  - Open questions: the repeat count; the prompt and forest version for S4 on the old tasks; reusing `numbers_ms2`; new limits.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Second round, preparation: drop, `main1` forests kept, Pages/Keynote republish, 12 new tasks, plans (Claude Code)
- **Why:** the user approved the second-round plan ("Go ahead with the plan … do not ask me any questions. Take choices on your own"). More OpenRouter credit was added.
- **Choices taken by Claude Code** (all in the Decisions list):
  - Complex tasks with option B: Terra ×2 and Luna ×1.
  - S4 on the old tasks with prompt v1 and `main1`'s forests.
  - Reuse `numbers_ms2`.
  - The smoke test (Pages and Keynote complex tasks, S1 and S4, rep 0, both models) runs as the first block of the final sweep `complex1`.
- **Drop `numbers_freeze_ab`:**
  - The task has a `dropped:` reason in `tasks/iwork.yaml`.
  - The runner skips dropped tasks. `analysis.Data` filters their runs, calls, actions and labels and names them at the top of the report.
  - The raw `results/main1` files are unchanged.
- **`main1` forests kept:** `results/topologies_main1/`.
  - Pages and Keynote are the stored `16.0` copies. Numbers comes from commit `efd502a`.
  - All nine sha256 prefixes (forest, core, id_map × 3 apps) match `results/main1/env.json`.
  - `HEAD` (390eb26, the user's commit) already holds the republished Numbers forest, so the old one had to come from `efd502a`.
- **Pages and Keynote republished** with the inserter rule ($0, no app):
  - Pages: UNG nodes 1723 → 1645, edges 1820 → 1741, forest 1831 → 1752, core 1528 → 1449 nodes and 18,715 → 17,379 tokens, coverage 65.2% → 62.2%. The text-box Arrange controls and the comment UI were only reachable through Text/Comment.
  - Keynote: edges 1703 → 1675, merge nodes 205 → 177, forest 2192 → 2138, clones 1392 → 1289, shared subtrees 11 → 10, core 1566 → 1512 nodes and 24,843 → 24,102 tokens.
- **12 new multi-surface tasks** (`extra`), designed against the stored forests (no recrawl) and the AppleScript dictionaries. Notes:
  - The installed apps are "Pages/Keynote Creator Studio" 16.0; `sdef` needs that app path.
  - Pages exposes only font, size and colour for text, plus `facing pages`. Keynote exposes shape opacity, rotation, reflection, size and object text, slide flags, transitions, and the document's auto play/loop/restart.
  - **Pages** (fixture: the shared four-paragraph report; target pre-selected with `select_paragraphs` or cmd+A). Font family, typeface and size in the Format > Style tab, plus Document > Facing Pages:
    - `title`: paragraph 1, Georgia Bold 28 pt, facing pages.
    - `body`: paragraphs 2–3, Times New Roman Italic 14 pt.
    - `note`: paragraph 4, Courier New Bold 16 pt, facing pages.
    - `all`: all text, Avenir Next Medium 13 pt.
    - `heading`: paragraph 1, Futura Medium Italic 24 pt.
    - `mixed`: paragraph 2, Baskerville SemiBold 18 pt, facing pages.
  - **Keynote** (fixture: title "Roadmap" plus one rectangle with the text "Milestones", selected by `select: Milestones`; its AX description is "Milestones, Rectangle", so `select: Rectangle` failed):
    - `geometry`: 300 × 200 pt, 30°.
    - `style`: reflection, 60% opacity, 45°.
    - `text`: bold 36 pt text, 70% opacity.
    - `playback`: auto play, loop and restart when idle.
    - `textgeo`: italic 40 pt text, 400 pt wide.
    - `mixed`: reflection, 28 pt text, loop.
  - Probe: typing 30° in Keynote's Arrange angle field reads back as AppleScript `rotation` 30, so the rotation checks match the UI.
  - `verify_checkers.py`: OK for all 12, and every sub-check fails on the fixture on its own (about 4 min of Mac time).
- **Runner:**
  - New plans: `complex` (`COMPLEX_TASKS` = the 18 tasks × S1–S4, in blocks: Terra r0, Luna r0, Terra r1; 216 runs) and `main_s4` (S4 on the 19 old tasks: Terra ×3 plus Luna on the 7 remaining `SMALL_TASKS`; 64 runs).
  - New filters `--models` and `--reps`.
  - `--reuse SWEEP` counts another sweep's finished, non-excluded runs as done (same prompt version required), recorded as `reused_sweeps` in `env.json`.
  - The `env.json` retrieval mode now says "per clause, round-robin merge".
- **Verified:**
  - `pytest` 50 passed (new: plan sizes, dropped task skipped).
  - Dry runs, $0, folders removed: `complex` (2 tasks × 4 settings) and `main_s4` with `--topologies results/topologies_main1 --prompts v1`. Its `env.json` topology and prompt shas equal `main1`'s.
- **Files:** `tasks/iwork.yaml`, `scripts/verify_checkers.py`, `src/macdmi/eval/{runner,analysis}.py`, `tests/test_runtime.py`, `topologies/{pages,keynote}/16.0/*`, `results/topologies_main1/`.

### 2026-12-02 · uncommitted (`feature/macdmi-full`) · Smoke test of the Pages and Keynote complex tasks (first block of `complex1`) (Claude Code)
- **Run:** `runner --plan complex --sweep complex1 --prompts v2 --reuse numbers_ms2 --tasks <12 Pages/Keynote ids> --settings s1 s4 --reps 0`.
  - 48 runs, 21:54–22:39 (44 min of Mac time, about 55 s per run including reset and check), $1.79, no harness errors.
  - Report: `results/report_complex1_smoke/report.md` (`analysis complex1 --out …`).
  - The user then asked to stop after the smoke test: no other sweep was started.
- **Results by model** (successful runs; calls = LLM calls including the 3-call overhead):

  | Model | Setting | SR | Calls | Time (s) | Tokens/task | $/task | Normalized core steps |
  |---|---|---|---|---|---|---|---|
  | Terra | S1 | 12/12 | 8.17 | 34.0 | 60,866 | 0.059 | 5.17 (12 tasks) |
  | Terra | S4 | 12/12 | 7.92 | 36.9 | 72,266 | 0.067 | 4.92 |
  | Luna | S1 | 11/12 | 10.09 | 42.9 | 80,137 | 0.008 | 4.00 (9 tasks) |
  | Luna | S4 | 10/12 | 8.90 | 43.2 | 83,136 | 0.008 | 3.67 |

- **Results by app** (successful runs; S1 → S4):
  - Pages, Terra: calls 10.7 → 10.0, 44 → 46 s, 84K → 98K tokens.
  - Pages, Luna: SR 5/6 → 4/6, calls 14.8 → 11.8.
  - Keynote, Terra: calls 5.7 → 5.8, 24 → 28 s, 37K → 47K tokens.
  - Keynote, Luna: calls 6.2 → 7.0, 23 → 31 s.
- **Per task, Terra calls (S1 → S4):**
  - Pages: body 9 → 5, all 9 → 6, note 13 → 10, heading 7 → 6, title 13 → 13, mixed 13 → 20.
  - Keynote: 5–6 vs 5–7 on every task.
  - One-shot (4 calls): Terra S4 0/12, Luna S4 1/10.
  - Per AppAgent call: S4 adds about 2.3–2.5K prompt tokens, a third of it the retrieved controls. Latency per call: Terra 3.3 → 3.6 s, Luna 3.7 → 5.3 s.
- **Findings:**
  1. **S4 helps where the targets hide behind pop-ups** (Pages font family and typeface lists: body, all, heading, note), as on the Numbers tasks.
  2. **Keynote's tasks are too shallow for DMI to help.** With the shape selected, the Style and Arrange tabs are already on screen. S1 fills size and angle fields in one action sequence (2–3 core steps), so S4 only adds context tokens and latency.
  3. **Hidden precondition: Pages opens the fixture in Screen View, where Document > Facing Pages is disabled.** Agents must use View > Exit Screen View first. Terra S1 found this by trial; S4 got `NOT_ENABLED` from `visit` (10 of the 13 failed S4 visits: 9 Facing Pages, 1 Document Body). The forest has no record of the precondition, so DMI cannot declare it. This caused all three agent failures: Luna S1 `title`, Luna S4 `note` and `mixed`. In each, the fonts were right and Facing Pages (plus size in `mixed`) was not, at the 30-call cap. It also caused Terra S4 `mixed`'s 20 calls.
  4. The other S4 visit failures: `Select All` disabled (Luna, `all`), `Georgia` and `Opacity` not reachable from the current screen (Luna). `search_controls` was used 18 times in 24 S4 runs.
- **Guard added:** the runner checks the key's `limit_remaining` (OpenRouter `/key`, free) before every paid run and stops when less than $0.50 is left. The key still has its $10 limit with about $6.6 left, while the rest of the plan needs about $10.5.
- **Proposed next (not started; the user asked to wait):**
  - Add a setup step "View > Exit Screen View" to the three facing-pages tasks (as W9 does for page view), set aside their 12 smoke runs, and re-run them.
  - Then the rest of `complex1` (144 runs: S2/S3 at rep 0, all of Terra rep 1; about 2.2 h and $8) and `main_s4` (64 runs; about 0.7 h and $2.4).

### 2026-12-03 · uncommitted (`feature/macdmi-full`) · Final round: uniform design, Screen View off, task replacements, `results/final/` (Claude Code)
- **Why:** the user's decisions of 2026-12-02/03 (Decisions list).
  - Rerun both batches with one design: prompt v2, the fixed forests, S1–S4, Terra ×2 and Luna ×2.
  - Nothing reused from earlier sweeps.
  - Complex tasks must cross surfaces.
  - Pages Screen View off (Option B).
  - Results in a new folder.
- **Batches:**
  - **Simple tasks:** the 19 remaining `main1` tasks (`numbers_freeze_ab` dropped).
  - **Complex tasks:** 18 multi-surface tasks, `runner.COMPLEX_TASKS`.
  - Results go to `results/final/simple/` and `results/final/complex/`. `main1`, `numbers_ms1/2` and `complex1` stay as history.
- **Update (same day, user decisions):** the design is now uniform: S1–S4 each with Terra ×2 and Luna ×2, so 16 runs per task. The simple batch is the 12 hand-written tasks (`runner.SIMPLE_TASKS`): simple 192 runs and complex 288, 480 in total; projected total project spend about $27.5. The design bullets below are the superseded first version.
- **Design** (plans `final_simple` and `final_complex`; superseded, see the update above):
  - S1, S3 and S4: Terra ×2 and Luna ×2. S2: Terra ×1 and Luna ×2, Claude Code's choice to stay under the $30 limit.
  - Both models at medium reasoning effort, like the paper's GPT-5 and GPT-5-mini main settings.
  - Blocks: Terra r0, Luna r0, Terra r1, Luna r1.
  - Size: 15 runs per task, so simple 285 and complex 270 runs (555 in total), estimated at about $17 and 7.5–8 h of Mac time.
- **Pages Screen View switched off:**
  - `TPOpenNewBasicDocumentsInScreenView` in `~/Library/Containers/com.apple.Pages/Data/Library/Preferences/com.apple.Pages` changed from 1 to 0, with Pages quit.
  - To restore: `defaults write <that path> TPOpenNewBasicDocumentsInScreenView -bool true`.
  - Confirmed three ways: the setting reads back 0; a harness-opened fixture has 1 page (Screen View reports 0); the View menu offers "Enter Screen View".
  - **Guard:** `env.require_page_view()` runs on every Pages reset. With 0 pages the reset raises instead of running (no fallback).
  - `pages_blank_page`'s setup step (View > Exit Screen View) was removed.
- **Harness fix (`ax/element.running`):** checking the 12 Pages checkers twice failed with "com.apple.Pages is not running" after a relaunch.
  - Cause: `NSRunningApplication`'s list is refreshed by run-loop notifications, which this process never runs, so after many quit/relaunch cycles the list was stale. The same family as the stale `frontmostApplication` in OS_DIFFERENCES §3.
  - Fix: the lookup now pumps the run loop for 50 ms first. `App._running` and `Element.application` share it.
  - Afterwards all checker runs passed.
- **Task replacements** (old entries keep `replaced_by:` for the earlier sweeps):
  - `numbers_ms_header`, with all four targets on the Text tab, becomes `numbers_ms_headcols`: header row italic, 18 pt, centred, plus 2 header columns (Table tab).
  - The six Keynote tasks, whose targets were visible once the shape was selected, become `keynote_ms_{numbers, layout, textstyle, show, fade, loop}`. Each spans 3–4 surfaces: Slide menu (Show Slide Numbers on All Slides), Style (opacity, reflection), Text (size, bold/italic), Arrange (angle, size) and Document (play automatically, loop, restart).
  - Keynote's forest has the font family and typeface pop-ups without their lists and no slide-transition list, so font and transition tasks were not used.
  - Probe: pressing Slide > Show Slide Numbers on All Slides through AX turns AppleScript `slide numbers showing` from false to true.
- **Verified:**
  - `verify_checkers.py` OK for all 37 tasks of both batches: the 12 Pages tasks in page view, plus the Numbers and Keynote simple and complex tasks.
  - `pytest` 50 passed.
  - Dry runs of `final_complex` (S1–S4) and `final_simple` (Terra r1: S1, S3, S4 only) OK; folders removed.
- **Smoke test started 01:48:** `--plan final_complex --sweep final/complex --prompts v2 --settings s1 s4 --reps 0`, 72 runs that are part of the final results. The key now has a $30 limit ($26.58 left).
- **Files:** `src/macdmi/{env.py,ax/element.py,ax/app.py}`, `src/macdmi/eval/runner.py`, `tasks/iwork.yaml`, `scripts/verify_checkers.py`, `tests/test_runtime.py`.

### 2026-12-03 · uncommitted (`feature/macdmi-full`) · Final round launched unattended: $35 ceiling, harness-error reruns, chain script (Claude Code)
- **Why:** at 01:59 the user approved all ten proposed operating defaults (listed below) and set a new hard limit: **$35 of new API spend from that moment**. The user won't come back during the round, and the project log is "the single most important instruction".
- **Operating defaults (approved):**
  1. Complex batch first, then simple, each in blocks Terra r0, Luna r0, Terra r1, Luna r1.
  2. Harness errors are set aside and re-run once at the end; agent failures are data and are never re-run.
  3. A harness bug is fixed and only the affected runs are re-run; prompts and tasks don't change mid-sweep.
  4. Stop at the budget ceiling; no limit gets raised by Claude Code.
  5. `caffeinate` (the user also keeps the Mac awake with an extension).
  6. Analysis reports for `final/simple` and `final/complex`, plus the failure judge (labels stay pending human confirmation).
  7. Regenerate the paper figures and macros, and update `docs/RESULTS.md` and the paper text. Don't touch the poster; list its changed numbers. `main1` stays as history.
  8. Turn Pages Screen View back on at the end.
  9. No commits or pushes.
  10. Full log and a final summary.
- **Budget baseline:** the OpenRouter key's total usage was **$4.2066 at 01:59 EST**, so the ceiling is a key usage of **$39.20**. The key's own credit limit is still $30, so the runner's `KEY_RESERVE` guard stops at a usage of $29.50 first (≈ $25.3 new). The projected need is ≈ $15, so this shouldn't bind.
- **Runner additions** (`eval/runner.py`):
  - `--max-key-usage X`: before each run, stop if the key's total usage is within `KEY_RESERVE` ($0.50) of X.
  - `--retry-harness`: at start, every `HARNESS_ERROR` record that isn't excluded becomes `<run_id>__harness1` with `excluded: true` (calls, actions and run folder relabelled by `set_aside`), so the run is redone once. `AppQuit` keeps its existing in-place retry (`__interrupted1`).
- **Chain script** (scratchpad `final_chain.sh`, started 02:0x under `caffeinate -dims`):
  1. Wait for the smoke process to exit.
  2. `runner --prompts v2 --max-key-usage 39.20 --plan final_complex --sweep final/complex` (the remaining 216 runs).
  3. The same for `--plan final_simple --sweep final/simple` (192 runs).
  4. `--retry-harness` on both sweeps.
  - Console output goes to `results/final/{complex,simple}/console.log`, with `=== chain …` timestamps.
- **Verified:** `pytest` 50 passed; `runner --help` shows both options.
- **Files:** `src/macdmi/eval/runner.py`, `CLAUDE.md` (hard-limit line).
- **Update 02:20:** the user wants to review the smoke results before anything else starts, so the chain was **stopped** (TaskStop; the smoke process kept running). After the user's review, the same chain runs unattended to the end.

### 2026-12-03 · uncommitted (`feature/macdmi-full`) · Smoke test of the final round done: S1 vs S4 on the 18 complex tasks, rep 0 (Claude Code)
- **What:** `final/complex` with `--settings s1 s4 --reps 0`: 72 runs (18 tasks × S1/S4 × Terra/Luna). They count as repeat 0 of those cells in the final results.
- **Time:** 01:48:05 to 02:47:12, i.e. 59.1 min of Mac time, 49 s per run.
- **Cost:** $2.5785 in total (`budget.json`; Terra $2.3413, Luna $0.2367).
  - Key usage after the smoke was $5.99, so $1.79 of the $35 has been used.
  - The key's credit limit has been raised (now $44.01 left), so the $39.20 ceiling (`--max-key-usage`) is the binding one.
- **Tokens:**
  - Terra: 305 LLM calls; 2,435,422 prompt, 36,176 completion and 5,378 reasoning tokens.
  - Luna: 283 calls; 2,260,636 prompt, 62,600 completion and 25,935 reasoning tokens.
  - The prompt cache hit 32–35% of prompt tokens (T4).
- **Results** (`results/report_final_complex_smoke/report.md`, from `macdmi.eval.analysis`):
  - **Success:**
    - Terra: S1 18/18, S4 18/18.
    - Luna: S1 17/18, S4 18/18.
    - The one failure is `numbers_ms_mixed` S1 with Luna: bold landed on only 1 of 5 cells. Size, wrap and footer were correct.
  - **Normalized core steps (F2):**
    - Terra: 7.39 → **3.56** (−52%), over 18 tasks.
    - Luna: 5.59 → **4.24** (−24%), over 17 tasks.
  - **Total steps and time per successful task (T3):**
    - Terra: 10.39 → 6.56 calls, 56.7 → 40.9 s, $0.0767 → $0.0533.
    - Luna: 8.59 → 7.22 calls, 33.5 → 37.2 s, $0.0067 → $0.0065.
  - **One-shot (S1 table):** S4 Terra 2/18, Luna 1/18.
  - **Overhead (T4):** S4 adds about 2.25k prompt tokens per AppAgent call, 32% of which is the retrieved topology. Latency per call: Terra 4.4 → 4.6 s, Luna 2.7 → 3.5 s.
  - **Executor (T6):** 56 `visit` calls, 104 commands, 103 OK (1 `PARSE_ERROR`), no fuzzy rescues, 1 surface closed. Half of the S4 actions were GUI actions (81 of 162). `search_controls` was used in 7 Terra and 6 Luna runs.
- **Per app** (core steps over tasks both settings solved, from `runs.jsonl` for this status note; the final tables will come from the analysis):

  | Model | App | S1 core | S4 core | S1 time | S4 time |
  |---|---|---|---|---|---|
  | Terra | Pages | 6.17 | 3.67 | 48 s | 39 s |
  | Terra | Numbers | 4.83 | 3.00 | 35 s | 40 s |
  | Terra | Keynote | 11.17 | 4.00 | 87 s | 44 s |
  | Luna | Pages | 5.67 | 4.17 | 33 s | 36 s |
  | Luna | Numbers (5 tasks) | 5.40 | 2.80 | 31 s | 33 s |
  | Luna | Keynote | 5.67 | 5.50 | 35 s | 40 s |

- **Findings:**
  - Every Pages run succeeded, so the Screen View fix holds (Facing Pages tasks included).
  - Terra's S1 has long Keynote outliers: `keynote_ms_fade` 27 calls, `keynote_ms_numbers` 22, `keynote_ms_show` 16. S4 took 5–7 calls on these.
  - With Luna, S4 brings no step gain on Keynote. Luna's S1 is already short there, and on `keynote_ms_fade` S4 took 13 calls.
  - With Luna, S4 is a little slower per task (3.5 vs 2.7 s per call), so it saves steps but not wall time.
  - No harness errors; nothing set aside.
- **Next:** the user reviews this. The rest of the round starts only after the user's go-ahead (see the 02:20 update above).
- **Go-ahead (02:57):** after reviewing the smoke results, the user approved the full run with everything, without further involvement. The chain (`final_chain.sh`, `caffeinate -dims`) restarted at 02:57:34: 288 runs planned in `final/complex`, 72 already done; key usage $6.00 (limit now $50). Expected: complex done about 06:00, simple about 08:15, harness reruns, then analysis, paper and docs; everything finished about 09:30.
- **Milestone 06:08:31:** `final/complex` done: 288 runs, 282 successes, 287 FINISH and 1 STEP_CAP, no harness errors. The sweep's `budget.json` total is $9.9965 (the smoke included; 2,406 LLM calls). The simple sweep started right after; its first runs take about 33 s each, so it should finish around 08:00.

### 2026-12-03 · uncommitted (`feature/macdmi-full`) · Final round complete: both batches, analysis, paper, docs, Screen View restored (Claude Code)
- **What:** the unattended chain ran to the end (02:57:34 → 08:08:57, exit 0), then the post-run steps the user approved (defaults 6–10).
- **Runs:**

  | Sweep | Runs | Successes | Wall clock | Run time (sum) | Cost | Agent LLM calls |
  |---|---|---|---|---|---|---|
  | `final/complex` | 288 | 282 (287 FINISH, 1 STEP_CAP) | 01:48–06:08 (incl. the smoke and a 10-min gate) | 4.2 h | $10.00 | 2,297 |
  | `final/simple` | 192 | 191 (192 FINISH) | 06:08–08:07 | 2.0 h | $4.90 | 1,205 |

- **Tokens, per sweep and model** (sums over `runs.jsonl`):

  | Sweep | Model | Runs | LLM calls | Prompt tok | Cached | Completion | Reasoning | Cost | Mean agent s/run |
  |---|---|---|---|---|---|---|---|---|---|
  | complex | Terra | 144 | 1,102 | 15,874,577 | 9,662,199 | 128,277 | 17,721 | $8.89 | 51.0 |
  | complex | Luna | 144 | 1,195 | 18,878,376 | 12,059,578 | 267,730 | 112,223 | $1.11 | 38.8 |
  | simple | Terra | 96 | 566 | 7,707,261 | 4,645,937 | 56,222 | 6,935 | $4.34 | 33.9 |
  | simple | Luna | 96 | 639 | 9,345,925 | 5,864,870 | 132,559 | 58,598 | $0.56 | 29.6 |

  - Retrieval embeddings for all S4 runs cost under $0.0001.
- **Budget:**
  - Key usage went from $4.2066 (01:59, the baseline of the user's $35) to $18.33 after the failure judge, so **$14.12 of the $35 was used**.
  - The whole final round, including the smoke's $0.79 before 01:59, cost ≈ $14.9.
  - Neither the $39.20 ceiling nor the $27 per-sweep stop was reached.
- **Incidents:**
  - 2 simple attempts hit `HARNESS_ERROR` before any LLM call: `numbers_total__s1__terra__r0` and `numbers_sort__s1__terra__r1`, both `LookupError: expected 1 running instance of com.apple.Numbers, found 0` right after the reset.
  - `--retry-harness` set them aside as `__harness1` (excluded) and re-ran each once; both re-runs succeeded.
  - The complex batch had no harness errors. No agent failure was re-run.
  - Open: why Numbers was not found running after a reset twice in 480 runs. Likely the same stale-list family as the `running()` fix, or a launch that had not registered yet.
- **Results** (`docs/results/final_{complex,simple}/report.md`; summary in `docs/RESULTS.md`):
  - **Success:**
    - Terra: 100% in every setting of both suites.
    - Luna, complex: 34/36 in S1–S3 and 36/36 in S4.
    - Luna, simple: 24/24 except S3 at 23/24.
  - **Normalized core steps, complex (S1 / S2 / S3 / S4):** Terra 7.19 / 4.89 / 2.94 / 3.58; Luna 6.38 / 6.19 / 4.38 / 3.97.
  - **Normalized core steps, simple:** Terra 3.17 / 2.50 / 2.88 / 3.04; Luna 4.08 / 3.79 / 3.71 / 3.04.
  - **Total steps, complex Terra:** S1 → S3 −41.7% (the paper: −43.5%), S1 → S4 −35.4%.
  - **Per app, complex Terra (S1 → S3):** Keynote 10.58 → 3.25, Numbers 4.83 → 2.08, Pages 6.17 → 3.50. Luna's Keynote barely changes (7.00 → 6.20; S4 5.40).
  - **S2 (forest as knowledge):** Terra −32% in core steps (complex), Luna −3%.
  - **S4 vs S3:** Terra −50% vs −59% in core steps; Luna −38% vs −31%. Prompt per AppAgent call: 10.9K tokens in S4 vs 31.2K in S3.
  - **Time per successful complex Terra run:** 61.5 s (S1), 47.2 s (S3), 43.1 s (S4).
  - **Cost per successful complex Terra run:** $0.075, $0.054, $0.052.
  - **One-shot, complex:** S3 17% (Terra) / 15% (Luna); S4 8% / 6%.
- **Failures (RQ3):** `failures.py` was run on both sweeps; labels are judge proposals, human confirmation pending.
  - Complex, 6 failures, all Luna:
    - `numbers_ms_mixed` S1 ×2 and S2 ×1: policy. Bold was never applied ("bold already enabled").
    - `pages_ms_body` S2: mechanism/navigation, step cap in the font list.
    - `keynote_ms_numbers` S3 ×2: mechanism. `set_texts` wrote 50% to the Opacity field and read it back, but the shape stayed at 100%.
  - Simple, 1 failure: `keynote_title_style` S3 Luna, mechanism. `select_lines` selected nothing.
  - The failures under DMI are in our state declarations (they verify the control, not the document). Recorded in OS_DIFFERENCES §4 as open.
- **Code:**
  - `eval/paper_outputs.py`:
    - S4 support; per-batch outputs through a tag (`--paper-tag Complex|Simple`: file suffix and macro prefix).
    - Topology and stability macros moved to `numbers_build.tex`.
    - New per-app table `tab_apps_*` (normalized core steps per app).
    - Per-task table: S1–S4 × model, with a two-row header.
    - New macros: `StepsCut*`, `CostChange*`, `TimeChange*`, `CoreCut*`, `TopoTokens*` (S4 counts the retrieved section), `SearchRuns*`, `VisitFail*`, `RunHours`, `Tasks`.
    - `Excluded` now counts set-aside attempts.
  - `eval/analysis.py`: `--paper-tag`, and `Data.set_aside` for excluded attempts.
  - The old `main1` paper outputs (`numbers.tex`, `tab_main.tex`, `tab_tasks.tex`, `tab_overhead.tex` and three figures) were replaced; they remain in git history.
- **Paper (`paper/macdmi.tex`):**
  - Rewritten for the final round: new subtitle and abstract; RQ2 adds the S4 question.
  - Contributions: retrieval variant and two suites.
  - Design: an S4 paragraph, the inserter rule, prompt v2, Screen View and the run-loop notes.
  - New "Task suites" section; methodology covers S4, the 2+2 protocol, run hours and cost.
  - Results: two-part main table, a per-app table, the complex per-task table, steps and cost figures for both suites, the per-task figure with S3/S4.
  - RQ3 failures; the Discussion on navigation depth, model strength, retrieval and commit-verified declarations.
  - Every number is a generated macro.
  - The token figure and the simple per-task table were cut to fit 8 pages; their numbers are in the text, Table 3 and the reports.
  - `tectonic` builds it: **8 pages including references**, no undefined references.
  - Three qualitative claims I had drafted were checked against the data and corrected before the build: S3 is slower than S1 on 2 Keynote tasks; "recovered from every failed command" was removed; "observed before typing" was removed.
- **Docs:**
  - `docs/RESULTS.md`: rewritten for the final round.
  - `docs/results/final_{complex,simple}/`: reports, figures and `failure_labels.csv`, copied for git.
  - `docs/results/crawl_summary.md`: regenerated for the republished topologies.
  - `docs/OS_DIFFERENCES.md`: Keynote `set_texts` commit gap; Screen View restored.
- **Pages Screen View restored (08:10):** Pages quit; `TPOpenNewBasicDocumentsInScreenView` read 0, written true, read back 1.
- **Poster (not touched, as agreed):** `paper/poster/build_poster.py` reads `generated/numbers.tex` and the `main1` macro names, so it can't rebuild until it is ported to `numbers_{build,complex,simple}.tex`. The existing `macdmi_poster.pptx` and `.pdf` are unchanged. Numbers to update (`main1` → final; complex suite / simple suite):
  - `Runs`: 156 → 288 + 192 = 480.
  - `SRTerraGui`: 100% → 100% / 100%. `SRTerraDmi`: 98.3% → 100% / 100%.
  - `CoreTerraGui`: 2.95 → 7.19 / 3.17. `CoreTerraDmi`: 2.73 → 2.94 / 2.88. `CoreLunaGui`: 3.86 → 6.38 / 4.08. `CoreLunaDmi`: 3.00 → 4.38 / 3.71.
  - S4, new: Terra 3.58 / 3.04; Luna 3.97 / 3.04.
  - `CostPremiumTerra`: +18% → `CostChangeTerraDmi` −28% / +28%.
  - `CacheTerraDmi`: 81% → 75% / 75%. `GuiShareDmi`: 71% → 37% / 71%.
  - `VisitRunsTerra`: 46/60 → 36/36 / 19/24. `OneShotPctTerra`: 12% → 17% / 12%.
  - `VisitCmds`/`VisitCmdsOk`: 61/60 → 466/444 / 85/79.
  - `CoreTokPages`: 18.7K → 17.4K. `CoreTokNumbers`: 26.6K → 20.6K. `SharedRules`: 31 → 34.
  - `RangeCrawlMin`, `RangeConfig` and `RangeReplayRelaunch` are unchanged.
  - The poster's "iWork-20" wording no longer matches the final suites.
- **Verified:**
  - `pytest` 50 passed.
  - Both analysis reports and the paper outputs regenerate from the logs.
  - The paper builds.
  - `results/final/*/runs.jsonl`: 480 kept runs plus 2 excluded.
- **Not done (by agreement):** no commits or pushes; the poster is not rebuilt; failure labels are not human-confirmed.
- **Files:**
  - `src/macdmi/eval/{paper_outputs.py,analysis.py}`
  - `paper/macdmi.tex`, `paper/macdmi.pdf`, `paper/generated/*`
  - `docs/RESULTS.md`, `docs/results/{final_complex,final_simple,crawl_summary.md}`, `docs/OS_DIFFERENCES.md`
  - `CLAUDE.md`

### 2026-12-03 · uncommitted · Poster updated with the final-round results (Claude Code for Sri Satya Vinay Venneti)
- What: `paper/poster/macdmi_poster_final.pptx` (the hand-made Google Slides draft, still on the `main1` numbers) was updated in place to the final round (`final/complex` + `final/simple`, 480 runs).
  - **Charts, all new, PNG at poster-scale type:** (a) normalized core steps S1–S4 for multi-surface vs single-surface tasks, both models ("gain follows navigation depth"); (b) prompt tokens per AppAgent call vs core steps on multi-surface tasks (retrieval: S3→S4 moves left at about the same height); stability redrawn in the same style, with colours that no longer reuse the S1–S3 palette.
  - **Text:** abstract, RQ2 (adds retrieval), Setup (30 tasks, 4 interfaces with S1–S4 definitions, 480 runs; the OSWorld-W/iWork-20 wording is gone), Solution bullets (34 shared rules, S4 retrieval), Evaluation stats (−42% Terra steps vs Office −43.5%; 7.2→2.9 core steps; −28% cost per successful run; 31K→11K prompt tokens S3→S4) with four insight bullets under the charts, Stability/failures (7 Luna failures: policy without DMI, control-not-document verification under DMI; 444/466 visit commands, 17% one-step, 44% GUI actions in S3/S4), and Next steps split into "Fix what we found" and "Future directions" with a new key takeaway.
  - Layout: Problem shortened (32 pt) so Setup has room; Next steps widened (8.1 in), Stability narrowed (10.2 in).
- Why: the user asked for the poster to show the new evaluation with insightful analysis of the plots and updated next steps.
- Files: `paper/poster/macdmi_poster_final.pptx`, `paper/poster/poster_figures.py` (new: draws the charts from `Data`/`normalized_core_steps`/`stability_results` and prints every number the poster quotes), `paper/poster/figures/*.png`, `CLAUDE.md` (command).
- Verified: `poster_figures.py` printouts match `docs/results/final_{complex,simple}/report.md`; the pptx passes `validate.py` (against the draft); rendered with Quick Look and inspected (no overflow or overlap).
- Follow-up (user request): the stability bullet now also explains the French bars ("In French, IDs mostly survive (70–87%) but name-matched paths drop to 15–30%"); the stats row moved down 0.3 in; PDF re-exported.
- Follow-up 2 (user request, after the replay result proved hard to explain): plain-language wording. Stability chart (b) is now "Routes that work from a fresh start" (no "core"); the bullet reads "Right control, wrong route" and gives the cause (the crawler credits a click with anything that appears after it, including side effects of edits and of earlier clicks; `crawl.py` diffs before/after snapshots and `restore` checks only the visible controls). Also: "mostly policy" for the non-DMI failures (the `pages_ms_body` S2 failure was labelled mechanism), the abstract's second gap, the first Next-steps item and the key takeaway use "routes". Re-exported the PDF and checked the render.
- Follow-up 3: stat labels corrected. "444/466" now reads "visit targets reached (multi-surface DMI runs)" (it counts commands inside `visit` calls of the 144 multi-surface S3/S4 runs, not runs). "44%" now reads "of S3/S4 actions still GUI clicks or typing": the earlier "typing values" was wrong, since 169 of the 255 GUI actions are clicks (55 `set_edit_text`, 30 `keyboard_input`, 1 coordinate click).
- Follow-up 4 (user request): a **Reflection** section (9, navy box, carries the key takeaway) and the iWork-mini framing.
  - Reflection, checked against the web on 2026-12-03:
    - OpenClaw is a self-hosted agent whose abilities come from `SKILL.md` skills, with a computer-use tool on macOS. That supports "a DMI skill (map + visit) would let them declare instead of click". Whether OpenClaw can load MacDMI's MCP server directly was not confirmed; its documented `openclaw mcp serve` is a server for channels, not a client.
    - OpenAI Dots (launched 2026-09-29: each Dot has its own cloud computer), Meta Muse (2026-09-08: runs on "Muse Secure VM") and Claude Duet (research preview 2026-10-21: works on its own virtual machine) all run on a dedicated machine. The question "should an agent's OS still be a GUI?" is tied to our own data: 44% of S3/S4 actions were still GUI.
  - Setup is now "Setup: iWork-mini", with a "Why our own" bullet. The user's draft said existing benchmarks have "a few less than 10" iWork tasks; that holds only per app in macOSWorld (5/9/5, 19 in total). MacAgentBench has 80 iWork tasks (20 task kinds × 4 variants). Both are mostly one change per task (task kinds as classified in the 2026-12-01 entry). The poster says: "macOSWorld has 19 iWork tasks and MacAgentBench 20 iWork task kinds, mostly one change each; ours need 3–4 changes across at least 2 surfaces." The paper does not use the name "iWork-mini".
  - "Fix what we found" was removed from the poster (user decision). Its three items stay open here:
    1. Test every stored route from a fresh start when the map is built; keep only routes that reproduce (fixes the 25–40% replay misses).
    2. Declarations that verify their effect on the document: `set_texts` commits the edit and checks the document property (e.g. shape opacity); `select_lines` returns an error on an empty selection (fixes all 3 DMI-setting failures).
    3. Toggle-aware `visit`: declare the wanted state ("ensure Bold is on"), read from `AXMenuItemMarkChar` or the toggle's value (fixes the `numbers_freeze_ab` failure of `main1`; the task was dropped for this reason).
  - Next steps (section 8) now lists only the future directions.
- Follow-up 5 (user feedback):
  - Reflection is a plain white section like the others (the navy box looked bad).
  - Next steps:
    - "Value-carrying declarations" was replaced. `visit` already carries values for text fields (`{"id", "text"}`, committed with Return in `executor._enter_text`), and agents used it on 103 of 477 multi-surface targets. The new bullet is "Declare states, not clicks ("Bold on", "opacity 50%"), set and checked in one call, so more runs finish in one step (now 17%)".
    - "External suites" became "Run existing agents on macOSWorld and MacAgentBench with and without DMI", which no longer repeats Setup's point that those suites lack multi-surface tasks.
  - Left column re-flowed so Setup has 1.2 in more height (Abstract, Problem and Motivation boxes trimmed to their text).
- Follow-up 6 (user request):
  - Title is now "MacDMI: Declarative Model Interfaces for LLM Agents on macOS" (62 pt, so it clears the logo).
  - The course footer line was removed, and the freed 1.2 in went to the bottom row. Body text there went up from 21.5–22 pt to 23–24 pt.
  - The last Next-steps bullet merges the external suites into one item: "Extend to the other Apple apps in macOSWorld and MacAgentBench, and run existing agents on them with and without DMI".
  - Print review (30×40 in) given to the user: about 800 words in text boxes, 55% of them at 21.5–24 pt. A redesign to about 500 words with body text ≥26 pt was proposed and is awaiting the user's go-ahead.
- Follow-up 7 (user go-ahead; the professor requires at least Abstract, Problem, Motivation, Solution, Evaluation and Next steps): print redesign.
  - **Structure:** the six required sections stay separate (Problem and Motivation are not merged); Setup (iWork-mini), Stability and failures, and Reflection stay as additions.
  - **Text:**
    - 507 words (was about 800).
    - Abstract and Problem at 32 pt; RQs and Setup at 30 pt; other body text at 28 pt; stat labels at 24 pt (the smallest text).
    - The Evaluation subtitle and the stat labels were shortened. Each takeaway is now one claim:
      - −59% core steps across surfaces vs −9% on one surface (Terra);
      - the map alone gives Terra −32% and Luna −3%;
      - retrieval gives Terra −50% vs −59% and beats the full map for Luna;
      - on Keynote, one task fell from 27 calls to 5.
    - Section 7 keeps two stats: 444/466 and "17% Terra S3 runs done in one step". The 44% GUI share appears only in Reflection.
    - Solution bullets: crawl time, config items, the MCP server and the S4 slice.
  - **Layout:**
    - The Solution box was trimmed to its content. Evaluation moved up 1.2 in, and the bottom row gained that height.
    - Abstract and Problem were sized to their text.
    - The "Pages - Numbers - Keynote" flow box now reads "Pages, Numbers, Keynote".
  - **Charts** (`poster_figures.py`):
    - Base font 23 pt; printed chart text is about 20 pt.
    - On the stability chart, equal adjacent bars share one label (no more "100100"), and the chart is taller.
    - The S2 legend reads "GUI + map", to match the poster text.
  - Verified:
    - `validate.py --original` passes.
    - The PowerPoint PDF render was inspected: no overflow, Gill Sans is embedded, one 2160×2880 pt page.
    - Every quoted number was checked against the `poster_figures.py` printout.
- Follow-up 8 (user request):
  - The poster text has no semicolons left; the sentences were split or joined with "and". It never had em dashes; the en dashes in ranges (35–74) and the minus signs (−42%) stay.
  - The second Reflection point is now an open question, with no claim from our data: "Agents own computers now (Dots, Muse, Claude Duet). Drop the GUI? Integrate something like DMI? We need to rethink the OS interface for agents."
  - Re-exported the PDF; `validate.py` passes; the render was inspected.
- PDF: `paper/poster/macdmi_poster_final.pdf`, exported by Microsoft PowerPoint (AppleScript `save as PDF`); one 30×40 in page, Gill Sans embedded; the render was inspected.
- Open: the poster text itself is typed (from the printed numbers), not generated; `build_poster.py`/`macdmi_poster.pptx` are still the old `main1` generator and output.

### 2026-12-07 · uncommitted · Demo video: plan proposed, nothing run (Claude Code for Sri Satya Vinay Venneti)
- What: proposed a plan for a demo video of one Keynote multi-surface task run live with Terra in S1, S2, S3 and S4, with a config slide before each setting, per-run results, then the final-round results.
- Proposed task: `keynote_ms_fade` ("Set the selected shape's opacity to 40%, rotate it to 15°, make it 250 pt tall, and show slide numbers on all slides."). In `final/complex` (Terra, r0/r1) it has the biggest spread of the Keynote tasks: S1 27/27 calls, 180/194 s, $0.216/$0.217; S2 7/7, 47/47 s, $0.054; S3 5/6, 44/40 s, $0.037/$0.047; S4 6/6, 37/40 s, $0.044/$0.041. All 8 runs succeeded.
- Proposed run: a new sweep `demo/keynote_fade`: `runner --plan final_complex --prompts v2 --tasks keynote_ms_fade --models terra --reps 0 --max-key-usage <cap>` (4 runs, about $0.35 expected), recorded with a screen recorder, then `scripts/walkthrough.py demo/keynote_fade`.
- Gap found: `scripts/walkthrough.py` does not read `retrievals.jsonl`, so S4's retrieval step (the forest slice and its cost) is not shown yet.
- Files: `docs/PROJECT_LOG.md` only.
- Verified: numbers above read from `results/final/complex/runs.jsonl`.
- Open:
  - [x] User go-ahead for the paid demo sweep (about $0.35) and the recording setup. Answered 2026-12-07: go ahead; record on the main Mac screen.
  - [x] User to confirm the task choice and the video structure. Answered 2026-12-07: `keynote_ms_fade`; on-screen text (no voice-over) with the poster's plots.

### 2026-12-07 · uncommitted · Poster talk script for sections 4–9 (Claude Code for Sri Satya Vinay Venneti)
- What: explained the poster's section 6–7 numbers to the user, then wrote a 4-minute spoken script for sections 4–9 of `macdmi_poster_final.pdf` (the PDF, not the PPTX, per the user), with a short "If asked" list.
- Clarifications recorded:
  - −42% is total LLM calls per successful multi-surface Terra run (10.19 → 5.94, S1 → S3); −59% is core steps (calls − 3; 7.19 → 2.94).
  - 480 = 30 tasks (12 single-surface + 18 multi-surface, 10 per app) × 4 interfaces × 2 models × 2 reps. 466 is the number of targets inside `visit` commands of the 144 multi-surface S3/S4 runs, unrelated to 480.
  - 17% vs the paper's >61% one-step: `visit` carries values only for text fields (103 of 477 targets), so toggles and pop-ups still need GUI actions afterwards; our tasks need 3–4 changes each; S4 spends a step on `search_controls`.
- Poster wording noted, not changed: "7 failures… With DMI, Keynote ignored a typed value" covers 2 of the 3 DMI failures; "declared targets reached" does not say it counts `visit` targets in the 144 multi-surface DMI runs.
- PDF (user request): `paper/poster/talk_script.pdf`, 3 pages, built with `cd paper/poster && pandoc talk_script.md -o talk_script.pdf --pdf-engine=tectonic -V geometry:margin=1in -V fontsize=12pt -V linestretch=1.25 -V mainfont=Arial -V monofont=Menlo` (Helvetica Neue lacks the → glyph); render inspected.
- Files: `paper/poster/talk_script.md` (new), `paper/poster/talk_script.pdf` (new), `docs/PROJECT_LOG.md`.
- Verified: task and run counts read from `results/final/{simple,complex}/runs.jsonl` (192 + 288 runs; 4/4/4 and 6/6/6 tasks per app); other numbers from `docs/RESULTS.md`.

### 2026-12-07 · uncommitted · Demo video recorded and built: keynote_ms_fade in S1–S4 with Terra (Claude Code for Sri Satya Vinay Venneti)
- What:
  - Recorded four live runs (sweep `demo/keynote_fade`, `--plan final_complex --prompts v2 --tasks keynote_ms_fade --models terra --reps 0`), one screen recording of the main display per setting. All four succeeded (4/4 checks each), $0.3627 in total, on a new OpenRouter key (limit $3, `--max-key-usage 2.5`).

    | Setting | LLM calls | Agent s | Prompt tokens | Cost |
    |---|---|---|---|---|
    | S1 | 15 | 97.0 | 118,904 | $0.1174 |
    | S2 | 7 | 49.6 | 171,655 | $0.0887 |
    | S3 | 8 | 53.9 | 212,679 | $0.1014 |
    | S4 | 7 | 42.3 | 58,581 | $0.0551 |

  - Finding: in S3 the first `visit` (#34 opacity = 40%, #2071, #2081, #563) failed at #34 with `AX error -25202 on AXIdentifier` (invalid element). The executor returned the structured error; the agent then used GUI actions and a second `visit` (#563, Show Slide Numbers on All Slides). This cost S3 extra calls (8 vs 5–6 in the final round). S1 needed 15 calls here vs 27 in both final-round runs. The video shows both, labelled as this run vs the final-round mean.
  - `scripts/walkthrough.py` now shows S4's retrieval (each query, clauses, k, embedding cost, and every hit as the exact line it gets in the prompt). `results/demo/keynote_fade/WALKTHROUGH.md` has every prompt, screenshot, reply and action of the four runs.
  - Video: `results/demo/keynote_fade/video/macdmi_demo.mp4` (6:38, 1920×1080, 30 fps, no audio). Order: title, task, configuration (model, effort, provider, agent, cap, OS and app versions), then per setting a config slide, the captioned clip (setup at 6×, S1 at 4×, S2–S4 at 2×; side panel shows each call's thought, actions and running calls/tokens/cost; header shows model and versions) and a result slide; a 4-way comparison (this run vs final-round mean); then 8 slides of overall results with the poster's text and figures; end slide.
  - Fixed `env.clear_recent_fonts`: a missing preferences domain (Keynote's container had no prefs file) now counts as "no list", like a missing key. Before, it raised and the reset failed.
- Why: user request for a demo video (2026-12-07).
- Files: `paper/video/record_demo.sh` (new), `paper/video/make_video.py` (new), `scripts/walkthrough.py`, `src/macdmi/env.py`, `docs/PROJECT_LOG.md`.
- How to run: `set -a; source .env; set +a; paper/video/record_demo.sh demo/keynote_fade keynote_ms_fade 2.5` (sandbox off, hands off the Mac), then `PYTHONPATH=src .venv/bin/python scripts/walkthrough.py demo/keynote_fade` and `PYTHONPATH=src .venv/bin/python paper/video/make_video.py demo/keynote_fade`.
- Verified: dry run (`--dry-run`) while recording; frames of every clip and slide inspected; `screencapture -v` was dropped because it left no file when stopped early (ffmpeg avfoundation, screen 0, used instead).
- Open:
  - [ ] Per-run numbers are computed from the logs; the overall-results slides quote the poster text (itself checked against `poster_figures.py`), not `macdmi.eval.analysis`.
  - [ ] Caption timing uses the prompt/response file times, so captions can be off by up to about 1 s.
  - [ ] No audio track; add music or voice-over in an editor if wanted.
- Committed (user request): `*.mp4` tracked with Git LFS (`.gitattributes`); the final video and the four raw recordings (about 430 MB) are LFS objects. **Superseded 2026-12-08:** the videos were taken out of the repo (see the 2026-12-08 entry). `results/*/*/video/build/parts/` (intermediate clips, regenerated by `make_video.py`) is gitignored. `docs/reference/DMI/` (upstream code dump) was left out.

### 2026-12-08 · `f4e527b9` amended (unpushed) · Demo videos taken out of git and Git LFS (Claude Code for Sri Satya Vinay Venneti)
- What: amended the unpushed demo commit `f4e527b9` (user said undoing it was fine): untracked the five videos in `results/demo/keynote_fade/video/` (`macdmi_demo.mp4` 167 MB, `s1`–`s4.mp4` 51–111 MB), deleted `.gitattributes` (the `*.mp4` LFS rule), and added `*.mp4` to `.gitignore`. The files stay on disk. The rest of the commit is unchanged (runs, walkthrough, `build/slides` and `build/panels` images, the video scripts); the commit message no longer mentions LFS.
- Why: user request (remove the video from Git LFS). The commit was amended, not reverted, so no LFS objects are uploaded on push. Plain git is not an option: the final cut is above GitHub's 100 MB file limit.
- Files: `.gitignore`, `.gitattributes` (deleted), `docs/PROJECT_LOG.md`.
- Verified: `git lfs ls-files` is empty; `git show --stat HEAD` lists no `.mp4` or `.gitattributes`; the five `.mp4` files are still on disk; the branch is 1 commit ahead of `origin/feature/macdmi-full`.
- Open:
  - [ ] The videos are not in any repo; share `macdmi_demo.mp4` some other way (course upload, Drive) if needed.
  - [ ] The local LFS store (`.git/lfs/objects`, about 430 MB) still holds copies; `git lfs prune` can free it once the old commit leaves the reflog.

### 2026-12-09 · uncommitted · Final research paper: intake and configuration (Claude Code for Sri Satya Vinay Venneti, academic-pipeline skill)
- What: started a fresh research paper on the final round, using the ARS `academic-pipeline` (full pipeline: quick research → write → integrity → review → revise → re-review → final integrity → finalize).
  - Sources read: this log, `docs/RESULTS.md`, `docs/results/final_{complex,simple}/report.md`, `docs/results/crawl_summary.md`, both `failure_labels.csv`, the final poster (`paper/poster/macdmi_poster_final.pdf`) and its figures, the proposal, `docs/OS_DIFFERENCES.md`, and `docs/Windows_DMI.pdf` (§1, §5).
  - **Not used (user instruction):** the old report in git history (`paper/macdmi.tex`, `paper/generated/`) and every sweep other than `results/final/` (`main1`, `numbers_ms*`, `complex1`, smokes are history). RQ1 crawl and stability data (`topologies/`, `stability/`) are used, as on the poster.
  - Template: the official ICML 2026 style (`icml2026.zip` from `media.icml.cc/Conferences/ICML2026/Styles/`): `icml2026.sty`, `icml2026.bst`, `fancyhdr.sty`, `algorithm*.sty`. ICML limit: 8 pages of main text; references and appendix do not count.
- Decisions: see the Decisions list (2026-12-09).
- Open:
  - [x] Stage 1 (quick): verify every citation. Done: 20 entries in `paper/report/refs.bib`, each checked against its publisher, arXiv or project page (see the next entry).
  - [x] New paper-output generator for the final round. Done: `src/macdmi/eval/report.py` (next entry).


### 2026-12-09 · uncommitted · Final research paper: generator, figures and first full draft (Claude Code for Sri Satya Vinay Venneti, academic-pipeline Stages 1–2)
- What:
  - **Stage 1 (quick research):** built `paper/report/refs.bib` (20 entries: DMI, UFO2, SWE-agent, OSWorld, macOSWorld, MacArena, MacAgentBench, GUIrilla, AutoDroid, AppAgent, AXIS, Gorilla, RRF, BM25, GUI ripping, Set-of-Mark, RAG, MCP spec, mcp-server-macos-use, Apple AXUIElement docs); every entry was checked against its publisher, arXiv or project page (authors, venue, pages, DOI).
  - **New generator** `src/macdmi/eval/report.py` (replaces nothing; the old `paper_outputs.py` outputs are not used). It reads only `results/final/{complex,simple}` (through `analysis.Data`), `topologies/*/16.0{,_unfiltered}/` and `stability/`, and writes `paper/report/generated/`:
    - `numbers.tex`: 414 `\newcommand` macros. Every number in the paper text is one of them (pattern `{Ms|Ss}{Terra|Luna}{SR|Steps|Core|Time|Cost|Tok|Prompt|Topo|Cache|Lat}{SI..SIV}`, plus `CoreCut`/`CoreChg` with bootstrap CIs, `Better`, `OneShot`, executor counts, crawl and stability values).
    - Tables `tab_main`, `tab_build`, `tab_pertask`, `tab_tasks` and the trajectory `traj_fade.tex` (keynote_ms_fade, Terra rep 0, S1 vs S3).
    - Figures `fig_steps.pdf` (core steps by suite with 95% CIs, and per app), `fig_tokens.pdf` (prompt tokens vs core steps), `fig_stability.pdf` (IDs unchanged, routes replayed). Palette: the poster's S1–S4 colours; new stability colours (relaunch `#6a4ce2`, resize `#ee7fac`, French `#008a17`) passed the dataviz CVD validator (the poster's set did not).
    - Statistics: normalized core steps over the tasks every interface solved (per model and suite); Δ = 1 − Σc_s/Σc_S1 with a paired percentile bootstrap over tasks (10,000 resamples, seed 585).
  - **Draft** `paper/report/macdmi.tex` (ICML 2026 `[preprint]` style, `icml2026.bst`): 8 sections + Impact Statement + Author Contributions; appendix A tasks, B per-task results, C example trajectory. Main text ends on page 8 (12 pages total, about 7,400 words incl. references and appendix).
  - **Build fixes:** tectonic (XeTeX) ignores `icml2026.sty`'s `times` under its default TU encoding and falls back to Latin Modern; `\usepackage[T1]{fontenc}` restores Nimbus Roman (Times), the font of the official example PDF, and with it the running head (the template's height check otherwise prints "Title Suppressed Due to Excessive Size", even for the official example under tectonic). The template files are unchanged.
- Findings (new numbers, all from the generator):
  - Multi-surface core steps, signed change vs S1 (95% CI): Terra S2 −32% (−53% to −1%), S3 −59% (−72% to −38%, fewer on 16/18 tasks), S4 −50% (−66% to −25%); Luna S2 −3% (−19% to +14%), S3 −31% (−50% to −10%), S4 −38% (−51% to −25%). Single-surface: every interval includes zero (e.g. Terra S3 −9%, −33% to +15%).
  - Executor (multi-surface S3+S4): 232 `visit` calls, 466 targets, 444 reached (95.3%); 13 parse errors (mostly a missing `entry_ref_id`), 8 NOT_FOUND, 1 TIMEOUT. Only 103 of 477 declared targets carried text.
  - Topology hashes on disk match `results/final/complex/env.json`.
  - **Correction:** `docs/RESULTS.md` says prompt v2 has "8" upstream in-context examples; `APP_EXAMPLES` has **10** (as this log said on 2026-12-02). The paper says ten.
- Run: `PYTHONPATH=src .venv/bin/python -m macdmi.eval.report` (writes `paper/report/generated/`), then `cd paper/report && tectonic macdmi.tex`.
- Verified: every generated value cross-checked against `docs/results/final_*/report.md` and the poster; all pages rendered and inspected (no overfull boxes; figures and tables inside their columns).
- Open:
  - [x] Stage 2 checkpoint with the user, then Stage 2.5 integrity check (references, claims, numbers), Stage 3 review. Stage 2 accepted by the user ("go ahead with the integrity check"); Stage 2.5 done (next entry); Stage 3 waits for the user.
  - [ ] Layout polish at Stage 5 (stretched list on page 4).


### 2026-12-09 · uncommitted · Final research paper: Stage 2.5 integrity check and corrections (Claude Code for Sri Satya Vinay Venneti, academic-pipeline)
- What: full pre-review integrity check of `paper/report/macdmi.tex`; report in `paper/report/pipeline/integrity_stage2_5.md`.
  - All 20 references re-verified (publisher, proceedings BibTeX, arXiv, DMI PDF); 100% of citation contexts and hand-typed numbers checked against the DMI paper, `results/final/*` logs, code and this log; originality check against the old report (0.4% 8-gram overlap: independent).
- Verdict: **FAIL before corrections** (2 serious, 14 medium, 5 minor), **PASS after round-1 corrections**, re-verified in the recompiled PDF (main text still ends on page 8).
  - Serious: MacArena cited as ICML proceedings (it is the AIWILD workshop @ ICML 2026; first name Viktor); the false statement "Luna is the only configuration that solved all 36 multi-surface runs" (Terra did in every interface).
  - Medium:
    - Provenance and accuracy:
      - Stability was measured on the 2026-12-01 crawls before the 2026-12-02 inserter-rule republish; now disclosed.
      - "Uncapped crawls": Pages was a 25-min capped run plus a resume.
      - "About fifteen" calls was really 17 (calls 4–20 of keynote_ms_fade S1 Terra).
      - "Every structured error recovered": now states that 2 of 15 such runs failed for another reason.
      - Restore-step claim replaced by the relaunch share (7/7/16%).
    - Hand-typed numbers replaced by macros.
    - The Δ definition was a reduction but reported as signed; now ratio − 1.
    - Wording:
      - Two citation overstatements: DMI's failure share, SWE-agent.
      - "Follows macOSWorld" became "like".
      - An unsupported Luna-Keynote causal explanation, replaced by a factual statement.
      - An RQ3 bullet mislabelled "policy".
      - "Halving the premium" was wrong.
    - Missing bibliography fields: AXIS and Gorilla pages and DOIs; OSWorld page range (unconfirmable) replaced by its DOI.
- Implementation: `src/macdmi/eval/report.py` gained the macros `MsSearches`, `MsSearchFontSize`, `VisitParseEntryRef`, `VisitErrRuns`, `VisitErrRunsFailed`, `RelaunchPct*`, `CrawlMax`, `TokPerControlRange`, `CoreTokRange`, `*NoGainSIII`, `TrajSearchCalls/First/Last` (trajectory macros now go to `numbers.tex`, because the main text uses them before the appendix); `refs.bib` and `macdmi.tex` corrected.
- Findings worth keeping:
  - Of the 31 multi-surface `search_controls` calls in S4, 20 looked for the font-size control: instructions give a size only as a value ("at 28 pt"), so per-clause retrieval misses it.
  - S1/S2 runs never attempted a DMI function, so the S2 result is not a harness leak.
- Failure-mode checklist: Modes 1, 2, 3, 5, 6, 7 CLEAR (2, 3 and 6 after correction); Mode 4 (shortcut reliance: the multi-surface suite was designed to need deep navigation) is flagged for reviewers, not blocking at 2.5.
- Open:
  - [x] MANDATORY checkpoint: user decision to proceed to Stage 3 (5-reviewer review). Answer: user approved ("yes, go ahead with the review", 2026-12-09).

### 2026-12-09 · uncommitted · Final research paper: Stage 3 review, Phase 0 (reviewer configuration) (Claude Code for Sri Satya Vinay Venneti, academic-pipeline)
- What: field analysis and four reviewer configuration cards for the 5-seat review of `paper/report/macdmi.tex`; written to `paper/report/pipeline/review_stage3_phase0.md`.
  - Every manuscript part was read: source, generated tables, and rendered PDF pages 4-7 for the figures.
- Configuration:
  - Field: ML systems / computer-use agents; quantitative, experimental.
  - Venue: none confirmed (`criteria_binding_unavailable`): ICML is the required template, not a submission target.
  - Panel:
    - Journal-Fit: an agents/ML-systems PC chair.
    - R1: agent-benchmark statistics.
    - R2: UIA/OSWorld GUI-agent researcher.
    - R3: model-based GUI testing plus macOS accessibility, which also holds the stakeholder check.
    - Plus the fixed Devil's Advocate, which is to probe Mode 4.
- Open:
  - [x] User confirms the reviewer cards (skill Iron Rule: Phase 1 waits for this). Answer: accepted as written ("yes, accept the cards and go ahead", 2026-12-09).

### 2026-12-09 · uncommitted · Final research paper: Stage 3 review, panel and decision (Claude Code for Sri Satya Vinay Venneti, academic-pipeline)
- What: full 5-seat sprint-contract review of `paper/report/macdmi.tex`. All files are in `paper/report/pipeline/stage3/`:
  - `contract.json`, `metadata.json`;
  - per seat (eic, methodology, domain, perspective, da): `*.phase1.md` and `*.phase2.md`;
  - `provenance.json`, `synthesis.md` (the Editorial Decision Package with its attachments), `author_letter.md`.
- Verification:
  - Contract valid (`check_sprint_contract`).
  - All five Phase 1 and Phase 2 cards PASS `check_phase_conformance`; every quoted anchor occurs verbatim in the manuscript.
  - Provenance PASS (replay-validated). All axes are false except role separation: the seats ran inline, in one session, sequentially, on one model family. Disclosed in the package.
  - `check_panel_synthesis` PASS; `check_author_letter` PASS.
- Decision: **Major Revision**, mechanical under the contract.
  - Every dimension scored warn: D1–D6, with two seats on D3. No block, and no DA CRITICAL.
  - F3 fired (two or more mandatory dimensions at warn); F5 also fired.
  - Required:
    - R1: scope "DMI carries over" to efficiency and build.
    - R2: report the sensitivity of Δ to 3 Keynote tasks. From Table 5, Terra's S3 change is −59% → about −41% without them, and S2's −32% → about +1%.
    - R3: "the gain follows navigation depth" is untested (depth is confounded with the number of changes).
    - R4: DMI's −43.5% comparison is not like-for-like.
  - 17 suggested changes (S1–S17). They include the DA's point that S3 vs S2 (Terra −40%, Luna −29%, robust to the outlier tasks) should be quantified and lead the declarative claim. Also figure labels, page-4 layout, stability intervals, a two-level bootstrap, run order, related work (Agent S, OS-Copilot, Windows Agent Arena, Crawljax, DroidBot; all found in an index) and stakeholders.
- Advisory: suggested references all found; the reviewer claim check did not run (no subagent dispatched); the acronym check ran on the PDF text.
- Mode 4 (shortcut reliance): the DA filed it as MAJOR M1, not CRITICAL. The suite design is disclosed, but the headline does not carry its scope.
- Open:
  - [x] MANDATORY review-decision checkpoint: user decides whether to proceed to Stage 4 (revision), and how to triage the 21 items. Answer (2026-12-09): pause the pipeline here ("This is just a course project. It is fine."). No revision is applied; the paper stays as compiled after Stage 2.5.
- Next steps (if the pipeline resumes): Stage 4 revise → Stage 3' re-review → Stage 4.5 final integrity check → Stage 5 finalize (includes the page-4 list fix) → optional Stage 6 process summary. Without resuming, the current PDF (`paper/report/macdmi.pdf`, passed Stage 2.5) is the submittable version.


### 2026-12-09 · feature/macdmi-full · Final research paper: layout fixes, final PDF, commit (Claude Code for Sri Satya Vinay Venneti)
- What: the two cosmetic fixes from the Stage 3 review (S2, S3), then the final PDF; the pipeline otherwise stays paused (no review changes applied).
  - Page 4: the S1–S4 list was stretched because `icml2026.sty` sets `\flushbottom`. `macdmi.tex` now sets `\raggedbottom` after the package loads, which also covers the appendix, so the separate appendix `\raggedbottom` was removed.
  - Figure 3: `_bars` in `src/macdmi/eval/report.py` takes `labels=False`. Panel (a) (with CIs) has no value labels, since Table 2 gives the values. Panel (b) has vertical 5.5 pt labels, so neighbours no longer run together.
- How to run: `PYTHONPATH=src .venv/bin/python -m macdmi.eval.report`, then `cd paper/report && tectonic macdmi.tex`.
- Verified:
  - Rendered pages 4, 6 and 8 checked.
  - The main text still ends on page 8 (12 pages in total).
  - No overfull boxes; only the template's pre-existing warnings and two underfull lines.
- Committed on `feature/macdmi-full` at the user's request.


### 2026-12-10 · feature/macdmi-full · Final research paper: Related Work moved after the Introduction (Claude Code for Sri Satya Vinay Venneti)
- What: `paper/report/macdmi.tex` now orders sections Introduction → Related work → Background: DMI → MacDMI → … → Conclusion, as ICML papers usually do. Before, it followed DMI's systems-paper order, with related work just before the conclusion. The text is unchanged, and no `\cref` pointed at the section.
- Verified:
  - Rebuilt with tectonic: no undefined references and no overfull boxes.
  - 12 pages; the main text still ends on page 8; Figure 1 stays on page 2, the same page as its first reference.

### 2026-12-12 · feature/macdmi-full · Final research paper: clarity review, Phase 0 (Claude Code for Sri Satya Vinay Venneti, academic-paper-reviewer)
- What: a second review of `paper/report/macdmi.tex`, this time for **clarity only**, at the user's request. Reader persona: the course professor, who has read only the proposal. Two kinds of finding: *under-framed* (a term or result missing the few words that say what it is, e.g. the abstract's "retrieved slice") and *over-detailed* (internals, bugs, run history such as the Pages crawl's 25-minute cap and resume). The user asked for the paper to be revised from the review afterwards.
- Files: `paper/report/pipeline/clarity_review/phase0.md` (field analysis, coverage, four reviewer cards: the course instructor, metrics/comparisons, DMI domain, macOS accessibility + technical writing; stakeholder check on Card #4).
- Open:
  - [x] User confirms the reviewer cards (skill Iron Rule: Phase 1 waits for this). Answer: accepted as written ("Yes go ahead", 2026-12-12).

### 2026-12-12 · feature/macdmi-full · Final research paper: clarity review, panel and decision (Claude Code for Sri Satya Vinay Venneti, academic-paper-reviewer)
- What: the five-seat clarity review of `paper/report/macdmi.tex`. All files are in `paper/report/pipeline/clarity_review/`: `contract.json` (round-1 contract, new `generated_at`, a clarity note in `agent_amendments`), `metadata.json`, `manuscript.tex` (the reviewed copy), `*.phase1.md` / `*.phase2.md` per seat, `*.conformance.txt`, `provenance_input.json` / `provenance.json`, `synthesis.md` (decision package with attachments), `author_letter.md`.
- Verified: contract valid; all five Phase 1 and Phase 2 cards PASS `check_phase_conformance`; every quoted anchor occurs verbatim in the manuscript; provenance PASS (all axes false except role separation: inline, one session, one model family); `check_panel_synthesis` PASS; `check_author_letter` PASS (one quotation paraphrased on the first run). Scripts run with the pyenv `python3` (has `jsonschema`) or `.venv/bin/python` (has `yaml`).
- Decision: **Major Revision**, mechanical (every dimension warn; F3 fired), but in substance a rewrite of wording: no new numbers or runs.
  - Required: R1 say what S4's retrieved slice is (the map's controls closest in meaning to the sub-task, with paths) and that "a third" means prompt tokens per agent call (consensus of three seats); R2 define navigation forest, the four interfaces, surfaces and core steps at first use, one name per quantity; R3 metrics in plain words before the formula; R4 name the metric and the differing setting in every DMI comparison.
  - 14 suggested (S1–S14): abstract's last sentence on routes; contributions in plain words; relation to the proposal (isolated environment, AX-Imp, second model); conclusion scope; counts/caption/caching; the "navigation depth" heading; cut run history (Pages cap and resume, rule-update order, re-run cause); background terms; compress design internals; failures by task content; anecdotes to lessons; macOS terms and stability procedure; stakeholders; "where people get lost".
- Advisory: no suggested references this round; the claim check did not run (no subagent); acronym check on the PDF text attached.
- Next: revise the paper from the roadmap (user asked for it with the review).

### 2026-12-12 · feature/macdmi-full · Final research paper: revised for clarity from the review (Claude Code for Sri Satya Vinay Venneti)
- What: applied all 4 required and 14 suggested items of `paper/report/pipeline/clarity_review/synthesis.md` to `paper/report/macdmi.tex`. Wording only: no number, table or result changed. The revision coaching step (Phase 2.5) was skipped, because the user asked for the paper to be revised directly.
  - **Terms framed (under-framed items):**
    - The abstract now says what the navigation forest is (a map with one click path to every control) and names the four interfaces.
    - S4 is defined in the abstract, the contributions and its own section as "the forest controls closest in meaning to the current sub-task", and "a third of the prompt" is now prompt tokens per call.
    - "Surfaces" (menus, sidebar tabs, pop-ups, dialogs) and the single-/multi-surface suites are defined in the introduction.
    - One name per quantity: forest (not map or slice), core steps (not navigation calls or core LLM calls), stored click paths (not routes).
    - The metrics paragraph gives the plain-word meaning before the formula.
    - Every DMI comparison now names its metric and setting, and the 8.58/7.94 ablation numbers are labelled with/without the forest (checked against `docs/Windows_DMI.pdf`).
    - "The gain follows navigation depth" became "The gain appears on multi-surface tasks, not single-surface ones".
    - Counts such as 16/18 say what they count; prompt caching is explained in a clause.
    - RQ3 failures are named by what the task asks, not by task ID.
    - The stability procedure, the coverage exclusions and macOS terms are explained in plain words.
    - The conclusion now says "DMI's design carries over" and that the effect on success could not be tested.
    - "Relation to the proposal" now covers AX-Imp, S0, the non-isolated crawl and the second model.
    - Limitations name who maintains the forest and what lies outside the results.
  - **Cut (over-detailed items):**
    - Run history: the Pages 25-minute cap and resume; the order of rule updates; the cause of the two re-runs; the run date.
    - Implementation internals: the selector string and its count of 16; the restore ladder, now one sentence; the byte-identical test wording; AXPress/AXPick/AXShowMenu; fuzzy-matching weights; the error-code list; the "11 tools" of the MCP server; the clause-splitting and round-robin details of S4; the "previous screenshot boxed" detail of S1.
    - Debugging stories: the colour-panel and inserter anecdotes; the run-loop and Screen View bugs; the dropped task, now stated as the toggle lesson.
    - The acronym UNG.
    - The unsupported "where people also get lost".
  - `src/macdmi/eval/report.py`: figure labels now match the text ("Normalized core steps"; "(b) Click paths replayed"). Regenerated: every `.tex` output is byte-identical, and only the figure PDFs changed.
- How to run: `PYTHONPATH=src .venv/bin/python -m macdmi.eval.report`, then `cd paper/report && tectonic macdmi.tex`.
- Verified: rebuilt; 12 pages; the main text (Conclusion) still ends on page 8; no overfull boxes or undefined references; pages 1, 4, 5 and 8 checked as rendered.
- Open:
  - [ ] Optional: a re-review (Stage 3') of the revised paper against the clarity roadmap.
  - [ ] Not committed (the user has not asked).

### 2026-12-12 · feature/macdmi-full · Final research paper: DMI named once; suites named iWork-mini (Claude Code for Sri Satya Vinay Venneti)
- What: at the user's request, `paper/report/macdmi.tex` now reads as the team's own work.
  - DMI is named once each in the abstract ("Inspired by it, we present MacDMI"), the introduction ("Our work takes its inspiration from ... DMI") and related work.
  - Related work now holds the one comparison with DMI's Office numbers: a 43.5% cut in calls against our 41.7%, plus the note that its success effect could not be tested here and that the crawler, forest builder and pruning were written by us.
  - Removed everywhere else: "following DMI", "as in DMI", "upstream", "DMI's ablation", "DMI's algorithms"; the in-text Office comparisons (crawl time, tokens per control, success baseline, 43.5%, the GPT-5 ablation, 61% one-shot, 81% policy failures).
  - Renamed: "Background: DMI" is now "Background: declarative GUI interfaces"; the RQ3 labels are "Without/With declarations".
  - The S3/S4 labels "GUI+DMI" stay, as the name of the interface type.
- What (iWork-mini): the 30 tasks are now called the **iWork-mini** benchmark, as on the poster: in the abstract, contribution 3, related work, the setup, the appendix caption and the release statement.
- Verified: rebuilt; 12 pages; the Conclusion still ends on page 8; no overfull boxes or undefined references; pages 1–2 checked as rendered.
- Not committed.

### 2026-12-12 · feature/macdmi-full · Final research paper: why we built iWork-mini (Claude Code for Sri Satya Vinay Venneti)
- What: `paper/report/macdmi.tex` now says why the team built its own benchmark (user request).
  - Related work, macOS benchmarks: most iWork tasks in existing macOS benchmarks ask for a single change; on such short tasks our single-surface results show no measurable gain; a declarative interface pays off when controls must be found across several menus, sidebar tabs and pop-ups, so we built iWork-mini with such tasks.
  - Setup, Apps and tasks: one sentence with the same reason, pointing to related work. The duplicate "most of those benchmarks' iWork tasks ask for a single change" clause was removed.
  - Framing (Claude Code's choice, stated to the user): the suite tests the setting a declarative interface is built for, not "to show gains". The Limitations already say it measures that regime, not how often it occurs in real use.
- Verified: rebuilt; 12 pages; the Conclusion still ends on page 8; no overfull boxes or undefined references.
- Not committed.

### 2026-12-12 · feature/macdmi-full · Final research paper: AI Usage Statement; page limit checked (Claude Code for Sri Satya Vinay Venneti)
- What: added `\section*{AI Usage Statement}` before the references in `paper/report/macdmi.tex`, with the user's text word for word. The line-break hyphens from the pasted copy ("de-velopment", "responsibil-ity", "re-viewed") were joined. The old Claude Code sentence in "Author Contributions and Other Statements" was removed as a duplicate; the sentence that Luna proposed the failure labels stays.
- Page limit (user): the report, excluding references and appendix, must be strictly under 8 pages. It already is: the main text, Impact, Contributions and AI Usage statements fill 7 pages plus most of page 8, and the references start on page 8.
  - I first read the limit as "must end on page 7" and tried moving Table 1 and Figure 4 to the appendix and cutting "What macOS changed". The user pointed out it was already under 8 pages, so all of that was reverted. No content was cut.
- Verified: rebuilt; 12 pages in total; nothing before the references runs past page 8; no overfull boxes or undefined references.
- Not committed.

### 2026-12-12 · feature/macdmi-full · Final research paper: RQ1 build paragraphs rewritten for Overleaf (Claude Code for Sri Satya Vinay Venneti)
- What: the user found the two RQ1 build paragraphs (crawl time, restoring state, configuration, core-topology size, coverage) unclear without prior context. They asked for LaTeX to paste into Overleaf, where they now edit the paper.
  - The rewrite explains in place: what the crawler presses and when it stops, why state must be restored, what a relaunch is, what the configuration items are, what the core topology and coverage are, where the dropped controls came from (insert thumbnails creating objects), and what a missing control means for a task.
  - It runs longer, so to stay under the page limit the "What macOS changed" paragraph in the Discussion is deleted (it repeated §4.1–4.2 and §6.3).
  - Tested in a scratch build: 12 pages; everything before the references ends on page 8; no overfull boxes.
- Files: the replacement text is saved at `paper/report/pipeline/clarity_review/overleaf_rq1_build_paragraphs.tex`. The local `paper/report/macdmi.tex` was **not** changed, so it is now behind Overleaf.
- Open:
  - [ ] Sync `paper/report/macdmi.tex` with the Overleaf version before the next local build or commit.

### 2026-12-12 · feature/macdmi-full · Final research paper: which end statements ICML requires (Claude Code for Sri Satya Vinay Venneti)
- What: checked the ICML 2026 Call for Papers and Author Instructions, plus two ICML 2025 outstanding papers on arXiv (CollabLLM 2502.00640; Train for the Worst 2502.06768), for the user's question on the three end statements.
  - **Impact Statement:** required for the main track; an unnumbered section before the references, next to the Acknowledgements; outside the 8-page limit.
  - **Author Contributions and Other Statements:** not an ICML section. Neither real paper has one; both have Acknowledgements (and CollabLLM an Impact Statement). Conflicts of interest go in a "Conflict of Interest Disclosure" paragraph at the end of the introduction, and only if there is a financial conflict.
  - **AI usage:** ICML 2026 only encourages explaining notable LLM use. ICML 2027 requires an "AI Disclosure Statement" before or after the references, outside the page limit. Neither real paper has one.
  - Also seen: the user's local `macdmi.tex` now contains the new RQ1 paragraphs but still has "What macOS changed".
- Open:
  - [x] User decides whether to drop "Author Contributions and Other Statements" (recommended; its code-release sentence could move into the paper body). Answer (2026-12-12): drop it; keep the Impact Statement; rename the AI statement to "AI Disclosure Statement".

### 2026-12-12 · feature/macdmi-full · Final research paper: end statements per ICML (Claude Code for Sri Satya Vinay Venneti)
- What (`paper/report/macdmi.tex`, the user's latest local copy):
  - Removed "Author Contributions and Other Statements".
    - Its code-release sentence moved to the end of the Metrics paragraph in the setup (code, forests, iWork-mini with checkers, and the number-generating script are in the repository).
    - Equal contributions, no funding and no competing interests were dropped; the Luna-judge note is already in RQ3.
  - Impact Statement edited:
    - "faster and more reliable" became "cheaper and faster" (success was at the ceiling, so reliability was not shown), with the multi-surface result as evidence.
    - Added the ethical point ICML asks for: accessibility access lets an agent operate any app, could automate unwanted actions, and MacDMI works only after the user grants the Accessibility and Screen Recording permissions.
  - "AI Usage Statement" renamed "AI Disclosure Statement" (ICML 2027's name); its text is unchanged.
- Verified: rebuilt; 12 pages; everything before the references ends on page 8 (with "What macOS changed" still in); no overfull boxes or undefined references.
- The same edits were given to the user as LaTeX for Overleaf.

### 2026-12-12 · feature/macdmi-full · Final research paper: repository URL (Claude Code for Sri Satya Vinay Venneti)
- What (`paper/report/macdmi.tex`): before this, the report said only that the code "is in the project repository", with no link.
  - Footnote on contribution 1 (MacDMI, "an open declarative interface for macOS"): "Code, forests, iWork-mini and analysis scripts: https://github.com/srisatyavinay/cse585_project."
  - The Metrics paragraph's sentence now ends "... are in the project repository, \url{https://github.com/srisatyavinay/cse585_project}."
  - Also asked: emails for all authors. ICML puts only corresponding authors in the affiliation footnote ("Correspondence to: ..."); `\icmlcorrespondingauthor` can be repeated, and the names are joined with commas. That footnote is also the only place the affiliation is printed, so it stays.
- Verified: rebuilt with tectonic; 12 pages; the main text still ends on page 8; no overfull boxes; the URL breaks cleanly in the page-2 footnote.
- Open:
  - [ ] The repository is private (checked with `gh repo view`), and `main` holds only the README. The user will make it public and merge the code into `main` before the link is useful.
  - [ ] Copy the two edits into Overleaf.
  - [x] Emails of the other three authors, if they are to be corresponding authors. Answer (2026-12-12): take them from the proposal; see the next entry.

### 2026-12-12 · feature/macdmi-full · Final research paper: all four authors as corresponding authors (Claude Code for Sri Satya Vinay Venneti)
- What (`paper/report/macdmi.tex`): added `\icmlcorrespondingauthor` lines for Aiden Dsouza (aidenrds@umich.edu), Samir Khanna (samirkh@umich.edu) and Arshdeep Singh Bhatia (arshsb@umich.edu), after Sri Satya Vinay Venneti. The emails come from the proposal's author line (`feature/dev:docs/CSE585_Project_Proposal.pdf`: "{aidenrds, arshsb, samirkh, srisatya}@umich.edu"). Each email is wrapped in `\mbox{}`, because without it LaTeX hyphenated "aiden-rds" and "arsh-sb" at line ends.
- Verified: rebuilt; the page-1 footnote lists all four, and no address is split; 12 pages; the main text still ends on page 8; no overfull boxes.
- Open:
  - [ ] Copy the four `\icmlcorrespondingauthor` lines into Overleaf.

### 2026-12-12 · feature/macdmi-full · Final research paper: citation check of every reference (Claude Code for Sri Satya Vinay Venneti, ARS academic-paper citation-check)
- What: checked all 20 `refs.bib` entries and all 30 `\cite` commands in `paper/report/macdmi.tex` against primary records: Crossref for the 9 DOIs; the arXiv API for the 12 arXiv versions; ACM DL, NeurIPS pages and the official NeurIPS BibTeX for venues; the 3 web sources fetched; and each claim about a source compared with that source's text (DMI PDF §5.3–5.6, benchmark papers' full text, the macos-use README, macOSWorld's task files).
  - **All 20 references are real** and match their DOI/arXiv records. 0 orphan citations or references; no undefined citations in the build.
  - **3 errors:**
    1. Intro, "24 of 45 [failures] came from this navigation": in DMI, 24/45 are all *mechanism-level* failures (navigation/localization 14/45, composite interaction 7/45, ...).
    2. Intro, "macOS benchmarks evaluate screenshot-driven agents": wrong for MacAgentBench, which also evaluates shell/AppleScript frameworks.
    3. `zhang2023appagent` leaves out author Yanda Li; the paper is now CHI '25 (10.1145/3706598.3713600).
  - **Flagged:** pages missing for `wang2026dmi` (296–310), `xie2024osworld` (52040–52094) and `memon2003ripping` (260–269); BM25's DOI now resolves to an Emerald record (vol. 4, pp. 1–174) that differs from the original vol. 3(4) pp. 333–389 citation (kept); "most of their iWork tasks ask for a single change" verified for macOSWorld only (19 single-app iWork tasks), not for MacArena or MacAgentBench.
- Files: `paper/report/pipeline/citation_check_2026-12-12.md` (full audit report, with suggested wording and a corrected AppAgent entry). `macdmi.tex` and `refs.bib` were not changed (citation-check is report-only).
- Open:
  - [x] User decides whether to apply the 3 fixes and the page additions (in the local copy and in Overleaf). Answer (2026-12-12): "fix them"; see the next entry.

### 2026-12-12 · feature/macdmi-full · Final research paper: citation fixes applied (Claude Code for Sri Satya Vinay Venneti)
- What:
  - `paper/report/macdmi.tex`, Introduction ¶1: "(24 of 45) came from this navigation rather than from understanding the task" became "(24 of 45) were mechanism errors, such as locating and navigating to controls or carrying out multi-step interactions, rather than misunderstandings of the task" (DMI §5.6, Fig. 6).
  - `macdmi.tex`, Introduction ¶3: "evaluate screenshot-driven agents" became "evaluate agents that act through screenshots, clicks and keystrokes (and, in MacAgentBench, also shell commands and AppleScript)".
  - `paper/report/refs.bib`: `zhang2023appagent` replaced by `zhang2025appagent`, the CHI '25 version with all nine authors (Yanda Li added), DOI 10.1145/3706598.3713600; the one `\cite` in Related Work was updated. Pages added: DMI 296–310, OSWorld 52040–52094, GUI ripping 260–269. A comment line in `refs.bib` records the check.
  - Not changed: BM25 metadata (kept the original vol. 3(4) citation); "most of their iWork tasks ask for a single change" (the user's 2026-12-12 decision; verified for macOSWorld only); the two optional wording notes (Set-of-Mark, UFO2 detection).
- Verified: rebuilt with tectonic; 12 pages; main text and end statements end on page 8, where the references start; no overfull boxes and no undefined citations; the bibliography now renders UFO2 as Zhang et al., 2025a and AppAgent as Zhang et al., 2025b.
- Open:
  - [ ] Copy the two sentence edits and the `refs.bib` changes into Overleaf.

---

### 2026-12-12 · feature/macdmi-full · Plan for a clean code-submission branch (Claude Code for Sri Satya Vinay Venneti)
- What: surveyed the tracked tree (25,820 files; `.git` 2.3 GB) to plan a code-only submission branch, as the user asked. Nothing was deleted or created yet.
- Findings: `results/final` is 229 MB (16,062 files, 9,035 PNG), of which 18 MB is the logged data outside `runs/`; `topologies/` + `stability/` are 25 MB. Code depends on `stability/` and `docs/results/manual_effort.csv` (analysis), `docs/reference/upstream_topologies` (`pytest -m upstream`, regenerable), `results/*/runs/` (walkthrough only). `eval/report.py` and `eval/paper_outputs.py` exist only for the paper. `analysis.py:332` names Claude Code in a label-provenance note. The paper links `github.com/srisatyavinay/cse585_project`, whose default branch `main` holds only the initial README.
- Proposal: an orphan branch (one fresh commit, no history) with src/tests/scripts/configs/tasks/topologies, the final-round logged data and reports, and a rewritten README; drop CLAUDE.md, AGENTS.md, .claude/, PROJECT_LOG, paper/, PDFs, probe_out/ and all non-final results.
- Open:
  - [x] User decisions: orphan vs normal branch; keep `results/final/*/runs/` (211 MB of screenshots and prompts) or not; keep `stability/`, `docs/OS_DIFFERENCES.md`, task docs; drop or keep `report.py`/`paper_outputs.py`; branch name and whether it becomes the default branch. **Answered 2026-12-12:** orphan; keep `runs/`; keep `stability/` and `manual_effort.csv`; keep OS_DIFFERENCES (lightly edited), drop the task docs; keep `report.py`/`paper_outputs.py`; reword the `analysis.py` provenance note; keep the report and poster, drop the video. Branch name and default branch still open.

### 2026-12-12 · `submission` @ `18b59794` (orphan) · Clean code-submission branch built (Claude Code for Sri Satya Vinay Venneti)
- What: built the orphan branch `submission` (one commit, no history, 16,213 files) in a separate worktree at the session scratchpad, so this checkout and `feature/macdmi-full` were not touched. Nothing pushed.
  - Kept: `src/`, `tests/`, `configs/`, `tasks/`, `topologies/`, `stability/`, `results/final/` (with `runs/` and `diag/`), `docs/OS_DIFFERENCES.md`, `docs/RESULTS.md`, `docs/results/{final_simple,final_complex,crawl_summary.md,manual_effort.csv}`, `paper/report/` (tex, pdf, bib, sty/bst, generated/), `paper/poster/` (final pptx/pdf, `poster_figures.py`, figures), `scripts/{verify_checkers,walkthrough,extract_upstream_topologies}.py`, `pyproject.toml`, `.env.example`.
  - Left out: CLAUDE.md, AGENTS.md, `.claude/`, PROJECT_LOG, `paper/video/`, `paper/report/pipeline/` (AI review records), `paper/poster/talk_script.*`, `paper/poster/build_poster.py` + `template.pptx` (main1-era builder whose input `paper/generated/` no longer exists), PDFs of the DMI paper and the proposal, `docs/TASKS_*.md`, `docs/reference/`, `probe_out/`, `scripts/probe_ax.py`, all non-final results.
  - Edits on the branch only: README rewritten (setup, usage, reproducing the final round, results file guide); `.gitignore` cleaned; "user decision" wording dropped from OS_DIFFERENCES and a runner comment; RESULTS.md no longer points to main1; `analysis.py` provenance note says "an AI assistant" instead of "Claude Code", and the two final report.md files were regenerated with it. `tasks/iwork.yaml` left byte-identical because env.json logs its sha (`385557c2f3745280`).
- Why: final project submission with code, setup and final results only (user request).
- Verified: `pytest` 50 passed, 15 deselected (upstream); `analysis final/{complex,simple}` regenerates report.md identical except the reworded sentence, F1–F3 PNGs byte-identical; `eval.report` numbers/tables identical, figure PDFs differ only in CreationDate; `--crawl-only` and `poster_figures.py` reproduce the committed files; `tectonic macdmi.tex` builds with no errors; no API keys in the tree.
- Open:
  - [ ] Branch name (`submission`) and how graders reach it: the paper links the repo root, whose default branch `main` holds only the initial README.
  - [ ] Remaining traces, left as logged data: `docs/results/manual_effort.csv` lists "Claude Code" as the person in both rows; the 7 `diag/` full-screen PNGs show a sliver of the VS Code / Claude Code panel; the jsonl logs contain the absolute local repo path (~9,000 times). The paper's AI Disclosure Statement names Claude Code (intended).
  - [ ] No LICENSE file (OS_DIFFERENCES decision 1 is still open).
  - [ ] To drop the per-run data later: delete `results/final/{simple,complex}/runs/` and `scripts/walkthrough.py`, and remove the walkthrough command and the `runs/<run_id>/` row from the README.
  - [ ] Remove the worktree when done: `git worktree remove <scratchpad>/submission` (the branch stays).

### 2026-12-12 · `submission_2` @ `cbb1dd84` (orphan) · Trimmed submission branch without per-run folders (Claude Code for Sri Satya Vinay Venneti)
- What: second orphan branch, same tree as `submission` minus `results/final/{simple,complex}/runs/` (screenshots, prompts, replies) and `scripts/walkthrough.py`: 180 files, results 18 MB. README: walkthrough command and the `runs/<run_id>/` row removed; a note says the runner writes per-run folders but they are left out for size. Built in a separate worktree in the session scratchpad. `diag/` (7 full-screen PNGs from failed resets) is still included.
- Pushes: `git push -u origin submission` (about 230 MB) started first, `git push -u origin submission_2` started while it was still running; both requested by the user. Results are recorded in the next entry.
- Verified: `pytest` 50 passed, 15 deselected; `analysis final/{complex,simple}` reports and F1–F3 identical to the committed copies; `eval.report` numbers and tables identical (figure PDFs differ only in CreationDate); `poster_figures.py` and `--crawl-only` reproduce the committed files.
- Open:
  - [ ] Which of `submission` / `submission_2` is the one to submit; delete the other on origin afterwards if wanted.

### 2026-12-12 · origin · Both submission branches pushed (Claude Code for Sri Satya Vinay Venneti)
- What: `git push -u origin submission` and `git push -u origin submission_2` both succeeded (exit 0). `git ls-remote` shows `submission` at `18b59794` and `submission_2` at `cbb1dd84`; both track their origin branches.
- Open:
  - [ ] Pick the branch to submit; make it the default branch on GitHub (or put it on `main`), since the paper links the repo root.
  - [ ] Remove the two scratchpad worktrees when done (`git worktree remove`); the branches stay.

### 2026-12-15 · `submission_2` @ `01ae57e6`, local `main` @ `af9eb307` · README rewrite, report link to the renamed repo, merge into main (Claude Code for Sri Satya Vinay Venneti)
- What:
  - The GitHub repository was renamed `srisatyavinay/cse585_project` → `srisatyavinay/MacDMI` (now **public**; all branches intact). `origin` now points to `https://github.com/srisatyavinay/MacDMI.git` (shared git config, so every worktree uses it).
  - `paper/report/macdmi.tex` replaced with the user's latest version (identical to this checkout's uncommitted copy), with both repository links (contribution footnote, Metrics paragraph) changed to `https://github.com/srisatyavinay/MacDMI`. The same two-link edit was made to this checkout's uncommitted `paper/report/macdmi.tex`, so the two copies are byte-identical. `macdmi.pdf` rebuilt with tectonic.
  - `README.md` rewritten from the user's README guide: title and one-line description, 3 badges, poster chart `steps_by_depth.png` as the hero figure, why it matters with headline numbers, contents, features, how it works (Mermaid diagram + S1–S4 table), tech stack, getting started (prerequisites, install, `.env.example`, macOS permissions), usage (offline analysis command with real output, MCP server, more commands, reproducing the final round), results table, logged-data guide, project structure, running tests, known issues and next steps, key challenges, team and acknowledgments, contributing, license. Every number taken from `paper/report/generated/numbers.tex` or `docs/RESULTS.md`.
  - Committed on `submission_2` (`01ae57e6`) and pushed. Merged into `main` locally with `--allow-unrelated-histories` (`af9eb307`; README add/add conflict resolved to the new README; tree identical to `submission_2`; `5680d21` kept as first parent, so a fast-forward for origin).
- Verified: fresh clone of `submission_2` in the scratchpad → `pip install -e ".[dev]"` OK, `pytest` 50 passed / 15 deselected, `analysis final/complex` report.md identical to the committed one. PDF: 12 pages, no overfull boxes or undefined references, main text ends on page 8, both links show `github.com/srisatyavinay/MacDMI`.
- **Not done: `git push origin main` was rejected** ("protected branch hook declined"). `main`'s protection has `lock_branch: true` (read-only), a required pull request with 1 approving review, and `enforce_admins: true`. Branch protection was left unchanged.
- Open:
  - [x] User: unlock `main` (Settings → Branches → main: turn off "Lock branch"; and the required review, or "Do not allow bypassing", since the owner cannot approve their own PR), then `git push origin main` from the `submission_2` worktree; local `main` is at `af9eb307`. Answer (2026-12-15): the user deleted the protection rules; see the next entry.
  - [ ] License for the repo (OS_DIFFERENCES decision 1 still open). README says no license yet, all rights reserved. Upstream DMI is MIT (Microsoft).
  - [ ] Overleaf copy of `macdmi.tex`: change the two repository links to the new URL.
  - [ ] Other branches (`feature/macdmi-full` docs, `submission`) still mention `cse585_project`; GitHub redirects the old URL.


### 2026-12-15 · origin `main` @ `af9eb307` · MacDMI merged into main on GitHub (Claude Code for Sri Satya Vinay Venneti)
- What: the user deleted `main`'s branch protection (the API now answers "Branch not protected"). `git push origin main` fast-forwarded `5680d218..af9eb307`.
- Verified: `git ls-remote origin main` = `af9eb307`; GitHub serves the new README (19,651 bytes, same as the local file) and `paper/report/macdmi.pdf` (212,524 bytes) on `main`.
- Open:
  - [ ] Branch protection on `main` is now off; re-add it later if wanted.


### 2026-12-15 · `main` @ `13a3e01e`, `submission_2` @ `2a0b7c95`, `feature/macdmi-full` · README points to the full results; latest report on this branch (Claude Code for Sri Satya Vinay Venneti)
- What:
  - README (on `main` and `submission_2`): the top links line and the "Logged data" section now point to `feature/macdmi-full` for the full evaluation results: the per-run folders of all 480 final runs (`results/final/{simple,complex}/runs/`, 192 + 288 folders, about 210 MB), the earlier sweeps (pilots, smokes, `main1`, `complex1`, `numbers_ms1/2`) with their reports, and the development history and project log; with a single-branch clone command.
  - The commit landed directly on `main` (`13a3e01e`), because the `submission_2` worktree had been switched to `main` (reflog: "checkout: moving from submission_2 to main", not run by Claude Code); pushed. Cherry-picked onto `submission_2` (`2a0b7c95`, tree identical to `main`) in a temporary worktree and pushed. The scratchpad worktree stays on `main`.
  - This branch: committed the latest `paper/report/macdmi.tex` (the user's version with the two `MacDMI` links) and the rebuilt `macdmi.pdf` (copied from `main`; every other `paper/report` file was already identical to `main`'s), together with this log.
- Verified: `git ls-remote` shows `main` at `13a3e01e` and `submission_2` at `2a0b7c95`; `git ls-tree` on `origin/feature/macdmi-full` lists 192 simple and 288 complex run folders.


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
| 2026-12-01 | Keep both topology versions: `16.0_unfiltered/` (pre-rule, 91%/93% coverage) next to the filtered `16.0/` | Sri Satya Vinay Venneti |
| 2026-12-01 | Resume the Pages crawl from where its 25-minute cap stopped it, not from scratch (`build --resume`) | Sri Satya Vinay Venneti |
| 2026-12-01 | Crawl state restore uses Cmd+Z before a relaunch (user suggestion); the Cmd+Z limit was raised to 4 for table probes | Sri Satya Vinay Venneti |
| 2026-12-01 | Stop the crawl loop after Numbers' shape context (Keynote crawled afterwards with the new rules) | Sri Satya Vinay Venneti |
| 2026-12-01 | Complete the code fixes before any experiment, then a real-LLM smoke test of S1, S2 and S3; Mac allowance from here 4 h | Sri Satya Vinay Venneti |
| 2026-12-01 | Agent observation: adopt upstream UFO2's annotation on substance (labelled rows, cells and scroll bars; `datavalue`; previous screenshot; type colours), plus macOS adaptations (visible-only labels, screen-region capture); all 12 proposed prompt, harness and task fixes approved | Sri Satya Vinay Venneti |
| 2026-12-01 | Task `pages_font_courier` asks for "Courier New" (plain Courier is not installed on macOS 27) | Sri Satya Vinay Venneti |
| 2026-12-01 | Font smoke tests use one never-used font per setting (Wingdings 1–3, then PT Mono / PT Sans / PT Sans Narrow) and start directly, without pre-verifying (verification applies the font and puts it in the recent list) | Sri Satya Vinay Venneti |
| 2026-12-01 | Evaluation runs may use about 3 h of Mac time; numbers may be increased | Sri Satya Vinay Venneti |
| 2026-12-01 | Task set: **mixed set of 20** (Pages 6, Numbers 8, Keynote 6): the 12 current tasks plus OSWorld-W W3, W9, E2, E3, E9, E11, P5, P7, with synthetic AppleScript starting documents. Replaces the earlier "cut tasks" decision | Sri Satya Vinay Venneti |
| 2026-12-01 | Crawl **Calculator** too, at the very end (RQ1 build data; no tasks) | Sri Satya Vinay Venneti |
| 2026-12-01 | Do everything without further questions; Claude Code takes the remaining choices and logs each one here. Full Disk Access granted to VS Code; $25 added to OpenRouter | Sri Satya Vinay Venneti |
| 2026-12-01 | (Claude Code, under the above) Use the original OSWorld-W instructions word for word; Luna subset = 8 tasks listed in the 2026-12-01 "Mixed task set" entry; W9 starts in page view; P7 keeps its forest gap (no Keynote re-crawl) | Claude Code |
| 2026-12-01 | (Claude Code) Add a third Terra S1+S3 repeat as the last block (pilot: <1 min per run); close menus and popovers before checking (not sheets); report config items instead of untimed manual hours | Claude Code |
| 2026-12-01 | **Cancel the Calculator crawl for now** (support code and `configs/apps/calculator.yaml` stay; crawl later with `build calculator`) | Sri Satya Vinay Venneti |
| 2026-12-01 | Project report: academic-paper skill, IMRaD systems paper, IEEE citations, LaTeX/PDF, English-only abstract, **under 8 pages**; outline approved | Sri Satya Vinay Venneti |
| 2026-12-01 | Author order on the report and poster: Sri Satya Vinay Venneti, Aiden Dsouza, Samir Khanna, Arshdeep Singh; revise both to cover every aspect of the project proposal | Sri Satya Vinay Venneti |
| 2026-12-02 | Explore an S4 interface (GUI+DMI with a retrieved slice of the forest instead of the whole core topology) using **embedding-based retrieval** (vectors), not BM25; embedding model and paid runs still to be approved | Sri Satya Vinay Venneti |
| 2026-12-02 | S4 embeddings: `openai/text-embedding-3-small` via OpenRouter (Claude Code's recommendation, accepted); first a real-LLM smoke test repeating the S1/S3 comparison on a small batch, then refine the S4 prompt | Sri Satya Vinay Venneti |
| 2026-12-02 | New multi-step Numbers tasks: 6 multi-surface tasks, target pre-selected, no colours; smoke S1 vs S4 with Terra ×1 and Luna ×1 | Sri Satya Vinay Venneti |
| 2026-12-02 | Port upstream DMI's AppAgent in-context examples (and visit rules) before the multi-step smoke (prompt v2; v1 kept for main1) | Sri Satya Vinay Venneti |
| 2026-12-02 | After `numbers_ms1`: treat toolbar insert buttons as leaves and republish (Numbers), retrieve per clause, reword the footer tasks, then rerun `numbers_ms` (S1 vs S4, `numbers_ms2`) | Sri Satya Vinay Venneti |
| 2026-12-02 | **Drop `numbers_freeze_ab`** from the evaluation (its two S3 failures came from `visit` blindly toggling a checkmarked menu item); no executor fix | Sri Satya Vinay Venneti |
| 2026-12-02 | Second round (later): no recrawl; the old tasks keep their `main1` S1–S3 results and only get S4; new complex tasks for Pages and Keynote like the Numbers ones; complex tasks run in S1, S2, S3 and S4 | Sri Satya Vinay Venneti |
| 2026-12-02 | Go ahead with the second-round plan; smoke-test Pages and Keynote (S1 and S4) first, then everything; no more questions: Claude Code takes the choices and logs time, tokens, cost, speed and steps. OpenRouter credit added | Sri Satya Vinay Venneti |
| 2026-12-02 | (Claude Code, under the above) Complex tasks: option B (Terra ×2, Luna ×1); S4 on the old tasks with prompt v1 and the `main1` forests; reuse `numbers_ms2` as repeat 0 of the Numbers S1/S4 cells; the smoke test is the first block of `complex1`; Pages tasks limited to text font/typeface/size plus facing pages (what the forest and AppleScript cover) | Claude Code |
| 2026-12-03 | No disclosure needed for replacing tasks: the project targets tasks spread across tabs/menus/pop-ups, so complex tasks must cross surfaces (single-screen tasks are out of scope) | Sri Satya Vinay Venneti |
| 2026-12-03 | Rerun **both** batches (simple, complex) with one design: prompt v2, fixed forests, S1–S4, **Terra ×2 and Luna ×2**, medium reasoning; **reuse nothing** from earlier sweeps; results in a new folder | Sri Satya Vinay Venneti |
| 2026-12-03 | Pages: switch Screen View off (Option B) and rerun the Pages tasks; replace `numbers_ms_header` and the six Keynote complex tasks; OpenRouter key limit raised (now $30); "Start with the plan" | Sri Satya Vinay Venneti |
| 2026-12-03 | (Claude Code) S2 runs Terra ×1 (Luna ×2) to stay under the $30 limit; results in `results/final/{simple,complex}`; the smoke test is S1+S4 rep 0 of all 18 complex tasks (part of the final results) | Claude Code |
| 2026-12-03 | **Uniform design**: S1–S4 each Terra ×2 and Luna ×2 in both batches (overrides Claude Code's S2 Terra ×1 choice, which the user had not asked for). The smoke runs count as repeat 0 of their cells (no re-running). **Simple batch reduced to the 12 hand-written tasks** (4 per app, one per tier); the 7 OSWorld-W tasks are not rerun (their `main1` results remain as history) | Sri Satya Vinay Venneti |
| 2026-12-03 | **Budget: $35 of new API spend from 01:59 EST** (key usage then $4.2066, so the ceiling is $39.20; replaces the $30 total). All ten proposed operating defaults approved; run everything to the end unattended. Keeping `PROJECT_LOG.md` complete is the single most important instruction | Sri Satya Vinay Venneti |
| 2026-12-03 | Don't auto-start the rest after the smoke test: the user reviews the smoke results first, then everything runs to the end without the user | Sri Satya Vinay Venneti |
| 2026-12-03 | After reviewing the smoke results: **go ahead with the full run and everything after it** (analysis, paper, docs, Screen View restore), with no further involvement | Sri Satya Vinay Venneti |
| 2026-12-03 | Poster: the "Fix what we found" items stay in the project log, not on the poster; an emphasized Reflection section (agent harnesses/skills, agents with their own computers) replaces them; the task suites are called "iWork-mini" on the poster | Sri Satya Vinay Venneti |
| 2026-12-03 | Poster redesigned for 30×40 in print: about 500 words, body text at least 28 pt. Following the professor's guideline it keeps separate Abstract, Problem, Motivation, Solution, Evaluation and Next steps sections, plus Setup, Stability and Reflection; title "MacDMI: Declarative Model Interfaces for LLM Agents on macOS"; no course footer | Sri Satya Vinay Venneti |
| 2026-12-07 | Demo video: `keynote_ms_fade` in S1–S4 with Terra, one live run each (paid, about $0.36), recorded on the main Mac screen; on-screen text, no voice-over; poster plots for the overall results | Sri Satya Vinay Venneti |
| 2026-12-08 | Demo videos are not kept in the repo: removed from Git LFS and gitignored (`*.mp4`); the unpushed commit that added them was amended | Sri Satya Vinay Venneti |
| 2026-12-09 | Final paper: written fresh with the ARS full pipeline; **ICML 2026 template (strict)**, `[preprint]` mode with names shown; at most 8 pages of main text (references and appendix excluded, appendix not assumed to be read); sources are the project log, `results/final/` and the poster; **the old report in git history must not be used** | Sri Satya Vinay Venneti |
| 2026-12-09 | Author line: Sri Satya Vinay Venneti, Aiden Dsouza, Samir Khanna, Arshdeep Singh Bhatia (name as on the poster) | Sri Satya Vinay Venneti |
| 2026-12-09 | Paper configuration and outline approved (Intro, Background, MacDMI design, Setup, Results RQ1–RQ3, Discussion, Related work, Conclusion; appendix with per-task table, tasks, trajectory, prompts), with paired per-task bootstrap 95% CIs for the core-step reductions; author contributions stated as equal | Sri Satya Vinay Venneti |
| 2026-12-09 | Paper numbers come from a **new generator module** (not the old `paper_outputs.py`); RQ3 failure labels are reported as unconfirmed judge proposals; Stage 1 research in quick mode (citation verification plus a few close works) | Sri Satya Vinay Venneti |
| 2026-12-09 | Stage 3 review (Major Revision, 4 required + 17 suggested changes) accepted as information only; the paper pipeline is paused before Stage 4, and the post-Stage-2.5 PDF stands ("This is just a course project. It is fine.") | Sri Satya Vinay Venneti |
| 2026-12-10 | Related Work goes right after the Introduction, as in ICML papers, not before the Conclusion as in DMI | Sri Satya Vinay Venneti |
| 2026-12-12 | Run a clarity-only review for a reader who has read only the proposal (cut run history and internals, frame terms in a few words), then revise the paper from it; reviewer cards accepted as written | Sri Satya Vinay Venneti |
| 2026-12-12 | Name DMI as the inspiration once (introduction, plus briefly in related work); write the rest as the team's own work. Call the task suites the iWork-mini benchmark, as on the poster | Sri Satya Vinay Venneti |
| 2026-12-12 | State in the paper why we built iWork-mini: existing macOS benchmarks' iWork tasks are too simple (mostly one change) for declarations to show a gain, so the multi-surface tasks span several surfaces | Sri Satya Vinay Venneti |
| 2026-12-12 | Add an "AI Usage Statement" section with the user's exact text. Page limit: the report excluding references and appendix must be strictly under 8 pages (the current length qualifies; no cuts) | Sri Satya Vinay Venneti |
| 2026-12-12 | Remove "Author Contributions and Other Statements"; keep the Impact Statement (content checked and edited); rename the AI statement to "AI Disclosure Statement" | Sri Satya Vinay Venneti |
| 2026-12-12 | Link the GitHub repository (repo root) in the report; the user will make it public and merge the code into `main` later | Sri Satya Vinay Venneti |
| 2026-12-12 | All four authors are corresponding authors, with the umich emails from the proposal | Sri Satya Vinay Venneti |
| 2026-12-12 | Submission branch: orphan (no history) with code, setup README, final results (including per-run folders), stability data, report and poster; no AI tooling files, project log, video, talk script or non-final results | Sri Satya Vinay Venneti |
| 2026-12-12 | Confirmed: `paper/report/pipeline/`, `paper/poster/talk_script.*`, `paper/poster/build_poster.py` and `template.pptx` stay out of the submission branch (checked: none of them is in `submission`) | Sri Satya Vinay Venneti |
| 2026-12-12 | Also publish `submission_2`: the submission tree without per-run folders (18 MB of results), as an orphan branch | Sri Satya Vinay Venneti |
| 2026-12-15 | `main` should hold `submission_2` (merge it); README rewritten following the user's README guide | Sri Satya Vinay Venneti |
| 2026-12-15 | Repository renamed to `srisatyavinay/MacDMI`; update `origin` and the links in the report `.tex` and PDF; the user's latest `macdmi.tex` goes into `main` with its compiled PDF | Sri Satya Vinay Venneti |
| 2026-12-15 | Branch protection on `main` removed (by the user) so the merge could be pushed | Sri Satya Vinay Venneti |
| 2026-12-15 | README on `main` points to `feature/macdmi-full` for the full evaluation results; the latest report (tex + PDF) also goes on `feature/macdmi-full` | Sri Satya Vinay Venneti |

---

## Evaluation design (approved 2026-11-30)

> **Partly superseded (2026-12-01):** the task set is now the mixed 20 (Pages 6, Numbers 8, Keynote 6), the run plan is in priority blocks within about 3 h, and the observation follows upstream UFO2. See Decisions and Next steps. The outputs and logging schema below still apply.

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
(Updated 2026-12-01 after the proposal review; Sri Satya Vinay Venneti: "we will see later".)

**Pending (action needed):**
1. Confirm the 2 failure labels (`numbers_freeze_ab`, S3, Terra and Luna; reviewed as policy/control_semantics) in `docs/results/main1/failure_labels.csv` (`human_category`, `labeller`), then re-run `analysis main1 --paper paper/generated` and rebuild the paper.
2. CRediT roles of Samir Khanna and Arshdeep Singh (the paper says "to be completed by the authors").
3. Commit the work (nothing is committed). Decide whether `stability/` (not gitignored) and `paper/poster/template.pptx` (course material) belong in the repo.
4. Lower the OpenRouter key limit from $50 to the agreed $30 (about $7.22 spent).
5. Optional: exercise `visit` through the MCP server against a live app (only tool listing and `get_topology` were verified; the evaluation used the executor in-process).
6. Optional: the Calculator crawl (cancelled; code and config ready).
7. Optional: a Keynote document-inspector crawl context, so the slide-size pop-up (P7) enters the forest.

**Different from the proposal** (all disclosed in the paper's "Relation to the proposal" paragraph unless noted):
- Changed or narrowed:
  1. Title: proposal "Taking Navigation Out of the LLM: Declarative Interfaces for Reliable macOS Agents"; paper "MacDMI: Porting Declarative GUI Interfaces for LLM Agents to macOS" (can be switched back).
  2. S1 baseline is a labelled screenshot plus the AX tree (UFO2-style, user decision 2026-11-30), not tree-only "AX-Imp".
  3. The optional S0 (screenshot-only) was not run.
  4. Crawls and runs used the evaluation Mac, not an isolated environment; safety came from the blocklist and rebuilt fixtures.
  5. Scope: Pages, Numbers and Keynote only; Calculator was dropped from the evaluation.
  6. Tasks: 12 hand-written plus 8 OSWorld-W; macOSWorld is compared in related work, not used as a task source.
  7. Manual effort is reported as configuration counts, not person-hours.
  8. Failure labels: judge plus one reviewer; human confirmation pending.
  9. The MCP server exists and is verified for listing and topology queries; the evaluation did not go through MCP.
- Weaker than planned:
  10. Success is near the ceiling (98–100%), so RQ2's "failures" dimension cannot be measured; the comparison rests on steps, tokens, time and cost.
  11. Repeats are uneven: Terra S1/S3 ×3, S2 ×1, Luna ×1 on 8 tasks.
- Beyond the proposal:
  12. A second model (GPT-6 Luna).
  13. A French-UI stability condition.
  14. The iWork-20 suite with verified checkers.
  15. The replay-from-clean finding (only 60–75% of core paths replay) and the stateful menu-item toggle finding.
- Limits held: about $7.22 of $30 spent; Mac time well under 6 h.
