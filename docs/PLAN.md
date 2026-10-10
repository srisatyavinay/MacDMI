# MacDMI-mini: Plan for a miniature, extensible implementation

## Context

The CSE 585 proposal ("Taking Navigation Out of the LLM") ports the Declarative Model Interface (DMI, EuroSys '26) from Windows/Office to macOS. The LLM declares *what* it wants (reach a control, set a state, observe a value) and deterministic code does the navigation. The full project covers:

- a crawler,
- a navigation forest,
- a declarative interface,
- an MCP server,
- a 3-4 system comparison (S0 screenshot, S1 AX-Imp, S2 Forest, S3 MacDMI),
- coverage/cost/stability metrics,
- a failure analysis.

This plan builds the **thinnest end-to-end slice** that touches every piece, on **2 apps**, so that:
- RQ1 (build), RQ2 (efficiency) and RQ3 (failures) can each be answered in a first, small form;
- every stage sits behind a small interface (the JSON graph schema and the tool list), so it can be scaled up later without a rewrite.

Repo is empty (README only), branch `feature/dev`. Swift toolchain exists, but we go with Python (see decisions).

## Key decisions (defaults, easy to change)

| Decision | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | `pyobjc` exposes AXUIElement; official `mcp` SDK (FastMCP); fastest iteration. Swap the AX layer for Swift later if speed matters. |
| AX access | `pyobjc-framework-ApplicationServices` (`AXUIElementCopyAttributeValue`, `AXUIElementPerformAction`, `AXUIElementSetAttributeValue`) | Same API as Apple's docs, no native build. |
| Mini apps | **TextEdit** (menus, Font panel, Preferences tabs, stateful toggles) and **Calculator** (flat, easy checker) | Good AX support, ship with macOS, trivially resettable, little destructive surface. |
| Navigation seed | The **menu bar** first, then windows/sheets/tabs reached from it | Menus are enumerable without clicking, so the crawler is cheap and safe. This is the macOS analogue of DMI's ribbon. |
| LLM | Anthropic API, one fixed model (e.g. `claude-sonnet-5-5`), temperature 0, same prompt across systems | Proposal requires model held fixed. |
| Baselines in mini | S1 (AX-Imp), S2 (Forest), S3 (MacDMI). S0 screenshot deferred. | S0 is optional in the proposal. |

## Architecture

```
            ┌────────────── offline ──────────────┐   ┌──────────── online ─────────────┐
 macOS app → │ ax.py → extract.py → crawler.py → graph.json → forest.json │ → resolver.py → dmi_server (MCP)
 (AX tree)   │ (wrap)  (controls)   (BFS+safety)  (UI Nav Graph) (1 path/ctrl) │  (access/set/observe)  ↑
            └─────────────────────────────────────┘   └─ imperative tools (S1/S2) ──┘  agent harness (LLM loop + metrics)
```

### Proposed layout

```
macdmi/
  pyproject.toml              # deps: pyobjc-framework-ApplicationServices, pyobjc-framework-Cocoa, mcp, anthropic, pytest
  src/macdmi/
    ax.py                     # thin AX wrapper: perms check, attrs, actions, children, set value, app launch/quit
    extract.py                # AX tree -> Control model (+ stable IDs), compact text rendering
    safety.py                 # denylist of destructive controls + isolation (fresh app state, scratch dir)
    crawler.py                # offline BFS exploration -> graph.json
    graph.py                  # UI Navigation Graph + forest construction -> forest.json
    resolver.py               # deterministic path execution + verification + structured errors
    dmi.py                    # declarations: access / set_state / observe; batch execution
    server.py                 # MCP server (FastMCP); --mode imp | forest | dmi
  eval/
    agent.py                  # LLM loop, fixed model, logs calls/tokens/latency per run
    tasks/*.yaml              # task text + setup + automatic success check
    run_eval.py               # systems x tasks x repeats -> results/*.jsonl
    report.py                 # tables: success, calls, tokens, latency, coverage, failures
  models/{textedit,calculator}/graph.json, forest.json    # committed artefacts
  tests/                      # unit tests on frozen AX fixtures + a few live smoke tests
  docs/                       # design notes, failure taxonomy
```

## Component specs

### 1. Control model and stable IDs (`extract.py`) - proposal §4.1
- `Control`: `id, role, title, value, enabled, actions, path_hint, parent_id, frame`.
- **Stable ID** = short hash of `(app bundle id, role, AXIdentifier or title, ancestor role/title chain, sibling index among same-role-and-title)`. This is deliberately NOT the memory address. IDs must survive an app relaunch.
- Compact renderer: one line per control, e.g. `[a3f9] MenuItem "Bold"  (Format > Font)`. Also prunes non-semantic groups. This is the text the S1 agent sees.

### 2. Safety and isolation (`safety.py`) - proposal §6
- Denylist by title/role: Quit, Close, Delete, Erase, Move to Trash, Save, Print, Share, Log Out, Restart, Shut Down, Empty, Reset, Clear Recent, Send, Export.
- Isolation for mini: launch the app against a throwaway working directory, fresh preferences (`defaults` domain backed up/restored), with no real documents open. Crawl only while a frontmost-app guard confirms the target app is still the one being driven.
- Crawler never presses an item flagged destructive. It records it as a `skipped_destructive` node, so coverage is still reported honestly.

### 3. Crawler (`crawler.py`) - proposal §4.2
- BFS/DFS with a budget (max depth, max nodes, wall-clock).
- Step: snapshot (set of control IDs) -> activate candidate control -> snapshot again -> `new = after - before` -> add edge `candidate --reveals--> new`.
- Backtrack by `Escape` / closing the sheet or panel, then re-verify the baseline snapshot. If it differs, relaunch the app and replay the known path (this is why the resolver is built on the same primitives).
- Seeds:
  1. the full menu tree (read-only, via AX children of `AXMenuBar`; submenus read without pressing),
  2. each non-destructive menu item that opens a window/sheet/panel,
  3. tabs/toolbars inside those windows.
- Output `graph.json`: `nodes{id: Control}`, `edges[{src, dst, via_action}]`, `meta{app, version, crawl_seconds, nodes_total, skipped}`.

### 4. Navigation forest (`graph.py`)
- Turn the graph into a forest: each control gets **exactly one parent**, so one unambiguous path. Choose the shortest path from a root (menu bar or main window). Tie-break deterministically (stable ID order).
- Controls reachable by several routes get one canonical route, with alternates kept in `alt_paths` for fallback (an extension hook).
- `forest.json`: `roots, parent[id], path[id] = [step ids with actions]`.

### 5. Resolver and verification (`resolver.py`) - proposal §4.3
- `reach(id)`: walk `path[id]`. For each step, check whether it is already revealed (skip if so), perform the action, wait for the expected child to appear (poll with timeout), then confirm.
- Re-find controls by *stable ID against a fresh snapshot*, never by cached handles.
- Failures return structured errors: `{code: NOT_FOUND | NOT_ENABLED | TIMEOUT | VERIFY_FAILED | DESTRUCTIVE_BLOCKED, step_index, expected, observed, hint}`. These are the raw data for RQ3.

### 6. Declarative primitives (`dmi.py`) - the "DMI" part
Three declarations, batchable in one call:
- `access(target)`: make the control reachable and activate it (e.g. press the "Bold" menu item).
- `set_state(target, value)`: reach it and set value/toggle state, then read back to verify (checkbox, text field, popup, slider).
- `observe(target | query)`: reach (if needed) and return the value/state. This is the only LLM-visible read besides the tree.

Each is idempotent where possible (`set_state` on an already-set toggle is a no-op).

### 7. MCP server (`server.py`) - proposal contribution 1
- FastMCP over stdio. One server, three tool-sets selected by `--mode`:
  - **imp (S1)**: `get_tree(app)`, `click(id)`, `type_text(id, text)`, `press_key(keys)`.
  - **forest (S2)**: same tools as S1, but `get_tree` also returns the forest outline. This is an ablation, so the LLM still acts imperatively.
  - **dmi (S3)**: `get_model(app)` (tree + forest), `declare([...access/set_state/observe...])`.
- Tool descriptions are fixed per mode; the system prompt is the same except for tool docs.

### 8. Agent harness (`eval/agent.py`)
- Own loop (not Claude Desktop) so metrics are exact: count LLM calls, input/output tokens, wall-clock latency, tool calls, steps; max-step cap; deterministic seed/temperature 0.
- Connects to `server.py` as an MCP client, or imports the tool functions directly for speed. The tool interface is identical either way.

### 9. Tasks and checkers (`eval/tasks/*.yaml`)
~10 tasks, each with `setup`, `prompt`, `check` (automatic, read from AX or from the saved scratch file):

| Tier | TextEdit | Calculator |
|---|---|---|
| Single step | Make text bold | Press `7` |
| Deep navigation | Format > Font > Show Fonts, set size 18 | Switch to Scientific mode (View menu) |
| Stateful | Preferences > New Document > set "Plain text" | Compute `12*34`, read result |
| Multi-step | Type text, centre it, make it italic, set 1.5 line spacing | Convert via Programmer view, read hex value |

Draw from macOSWorld/OSWorld wording where it fits, and note which ones are borrowed.

### 10. Evaluation and report (`eval/run_eval.py`, `report.py`)
- Matrix: {S1, S2, S3} x tasks x 3-5 repeats. Resets app state before each run.
- Metrics: success rate, LLM calls, tokens, latency per task and per system. Build-side metrics: **control coverage** (controls in graph / controls seen via a full manual walk of a sample), exploration time, number of manual allowlist/denylist edits, and **stability** (re-crawl after changing a setting/language/window size, then diff the IDs).
- Failure taxonomy buckets (seeded from resolver error codes): `AX-missing`, `AX-wrong-role`, `ambiguous-path`, `timing`, `destructive-blocked`, `LLM-mistake`, `verification-mismatch`.

## Milestones (each ends in something runnable)

0. **Bootstrap (0.5 d)**: `pyproject`, venv, Accessibility permission granted to the terminal, `ax.py` prints TextEdit's tree.
1. **Extraction (1-2 d)**: `extract.py` with stable IDs + compact renderer. Done when the same control gets the same ID across 3 relaunches (unit test).
2. **Imperative baseline (S1) (1-2 d)**: `server.py --mode imp` plus the agent harness. Done when an agent completes "bold the text" end-to-end and logs metrics. **This is a complete project on its own, so ship it first.**
3. **Crawler + safety (2-3 d)**: menu-bar crawl for TextEdit then Calculator. Done when `graph.json` has >95% of menu items and zero destructive presses in the log.
4. **Forest + resolver (2 d)**: `graph.py`, `resolver.py`. Done when `reach(id)` succeeds for every non-skipped control in the forest from a cold app.
5. **DMI primitives + S2/S3 modes (1-2 d)**: `declare` tool, forest-aware `get_model`. Done when the same agent runs S1/S2/S3 by changing only `--mode`.
6. **Tasks + eval (2 d)**: ~10 tasks with checkers, matrix runner, JSONL results.
7. **Report + failure analysis (1-2 d)**: tables, taxonomy, stability re-crawl, write-up.

Total is about 2-3 weeks part-time. Milestones 0-2 are the fallback deliverable if time runs short; the proposal's own scope clause ("narrow to a subset") allows it.

## Extension points (how to scale later)

- **More apps**: add `models/<app>/` and a task folder. Nothing in `resolver`/`dmi` is app-specific. Per-app config is limited to the seed roots plus the denylist additions.
- **Richer crawling**: swap the BFS for GUIrilla-style exploration, or add alternate paths and fallback routes (`alt_paths`) in the resolver.
- **Screenshot baseline (S0)**: add a `--mode screen` toolset (screencapture + CGEvent mouse/keyboard) behind the same harness.
- **Faster AX**: reimplement `ax.py` in Swift behind the same function signatures (JSON over stdio).
- **Incremental re-crawl** for interface changes: diff graph versions by stable ID, re-explore only changed subtrees.
- **Other models**: the harness takes a model name/provider adapter.

## Risks and mitigations

- **AX gaps** (some controls expose no actions/titles): log as `AX-missing`, count it against coverage, and prefer apps with good support. This is expected data for RQ3.
- **Timing flakiness**: poll-until-condition with timeouts rather than fixed sleeps; record `TIMEOUT` errors.
- **Permissions**: Accessibility (and Automation if AppleScript fallbacks are used) must be granted to the terminal/IDE. Document it in the README.
- **Destructive actions during crawl**: denylist + fresh scratch state + never crawl with real documents open.
- **Scope creep**: no new app or feature until S1->S3 runs on TextEdit with a report.

## Verification

- `pytest tests/` : unit tests on frozen AX-tree fixtures (IDs, forest uniqueness: every control has exactly one path, no cycles) and the resolver against a fake in-memory UI.
- Live smoke (manual, macOS only): `python -m macdmi.crawler --app TextEdit` -> inspect `models/textedit/graph.json` counts and skipped list; `python -m macdmi.resolver reach <id>` for 5 random controls from a cold start.
- MCP check: run `server.py --mode dmi`, connect with the MCP inspector / Claude Desktop, call `declare([{"access": "<Bold id>"}])`, confirm TextEdit state changes.
- End-to-end: `python -m eval.run_eval --systems s1 s2 s3 --repeats 3` then `python -m eval.report`. Expect S3 to show fewer LLM calls than S1 on deep-navigation tasks. If it does not, that is a finding and goes into the RQ3 analysis, not a bug to hide.

## First actions once approved

1. Scaffold the repo layout and `pyproject.toml`; commit on `feature/dev`.
2. Implement `ax.py` + `extract.py`, and dump TextEdit's tree to check the permission and ID stability.
3. Stand up S1 server + harness and run one task to get the first metrics row.
