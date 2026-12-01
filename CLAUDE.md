# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

MacDMI-mini (CSE 585): a macOS port of DMI, the Declarative Model Interface (Wang, Li, Chen, EuroSys '26; `docs/Windows_DMI.pdf`). The original DMI runs on Windows/Office via UI Automation. This port uses the macOS Accessibility API (`AXUIElement` via pyobjc). The LLM declares *which control / what state / what to observe*. Deterministic code navigates menus and dialogs, acts, verifies, and returns structured errors. The proposal (`docs/CSE585_Project_Proposal.pdf`) defines RQ1 (build cost/coverage/stability), RQ2 (efficiency S1 vs S2 vs S3) and RQ3 (failure analysis). Target apps: **TextEdit** and **Calculator**.

Key docs: `docs/PLAN.md` (design spec and extension points), `docs/RUNNING.md` (setup, permissions, step-by-step live testing), `docs/RESULTS.md` (the project deliverable), `PROJECT_LOG.md` (history and open gaps).

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'    # Python >= 3.11
.venv/bin/pytest -q                                            # unit tests, in-memory fake UI, no permissions needed
.venv/bin/pytest tests/test_macdmi.py::test_forest_paths       # single test
```

Live commands need the macOS Accessibility permission on the *host app* (Terminal, VS Code, ...), not on Python:
```bash
.venv/bin/python .claude/skills/run-macdmi/driver.py check      # exit 0 = trusted, 2 = not
.venv/bin/python .claude/skills/run-macdmi/driver.py selftest   # pytest + fake crawl + declarative set_state
.venv/bin/python .claude/skills/run-macdmi/driver.py crawl-textedit   # writes models/textedit/
.venv/bin/python -m macdmi.crawler --app com.apple.calculator --out models/calculator
.venv/bin/python -m macdmi.server --app com.apple.TextEdit --mode dmi --model-dir models/textedit   # MCP stdio
.venv/bin/python -m eval.run_eval --systems s1 s2 s3 --tasks te_bold --repeats 1   # needs ANTHROPIC_API_KEY
.venv/bin/python eval/report.py results/run.jsonl
.venv/bin/python -m eval.agent_cli begin s3 te_bold | call get_model '{}' | end "DONE ..."   # hand-driven run, no API key
```

**Live commands take over the Mac.** They quit and relaunch TextEdit and Calculator, send real keystrokes through CGEvent (the target must stay frontmost), and temporarily switch TextEdit's Settings > New Document to Rich text. Don't run them unless the user asks. Tell the user before you start.

## Architecture

Pipeline: `ax.py` → `extract.py` → `crawler.py` → `graph.json` → `graph.py` → `forest.json` → `resolver.py` → `dmi.py` → `tools.py` → `server.py` (MCP) / `eval/`.

- **Duck-typed AX boundary.** Everything above `ax.py` uses two small interfaces: Node (`role, title, value, children(), press(), set_value(), focus()`, ...) and App (`launch, quit, roots, press_keys, type_text, wait`, ...). `tests/fakeui.py` implements both as an in-memory TextEdit-like app, so the crawler, forest, resolver, DMI, toolsets and agent loop are all unit-tested without macOS. A new AX capability has to be added to **both** `ax.AXNode`/`MacApp` and `fakeui.FakeNode`/`FakeApp`.
- **Stable IDs** (`extract.snapshot`): `sha1(bundle | ancestor role:label chain | role | label | sibling index)[:8]`. Labels are part of the hash, so IDs change with locale and macOS build. The committed `models/*` and the labels in `eval/tasks/*.yaml` (e.g. British "Centre") belong to the machine that crawled them. After a locale or OS change, re-crawl and update the task labels. Never cache AX handles: the resolver re-finds controls by ID in a fresh snapshot every time.
- **Control.kind**: `"menu"` controls are reached through the forest path. `"window"` controls already on screen are returned directly by `Resolver.reach`.
- **Graph → forest** (`graph.py`): edges are `reveal` (pressing src exposes dst; costs 1) or `contains` (free). `build_forest` runs a Dijkstra with deterministic tie-breaks by ID. It gives every node one parent, and `path[id]` is the list of control IDs to press before reaching it. `alt_paths` is recorded but the resolver does not use it yet. `validate` checks forest invariants (`meta.forest_errors` must be empty).
- **Crawler**: reads the whole menu tree without pressing anything, then opens "opener" items. Those are items ending in "…", or an explicit `--openers` list, because TextEdit's `Show Fonts` has no ellipsis. It explores one level of tabs inside each window. `reveal_only` drops structural edges that would create a shortcut skipping the revealing action. Destructive items are never pressed and are listed in `meta.skipped`.
- **Safety** (`safety.py`): a word-boundary denylist (Save, Quit, Close, Open, Delete, Clear, ...) that is role-aware: `SAFE_ROLES` like RadioButton/Tab are never blocked. `EXCLUDED_SUBMENUS` covers submenus that leave the app. The resolver raises `DESTRUCTIVE_BLOCKED` for these; don't weaken this without asking.
- **Resolver / DMI**: failures are `DMIError` with codes `NOT_FOUND | NOT_ENABLED | TIMEOUT | VERIFY_FAILED | DESTRUCTIVE_BLOCKED | BAD_TARGET | BAD_DECLARATION`. These are the RQ3 data. `DMI.declare` runs `access` / `set_state` / `observe` in order and stops at the first failure. `set_state` is idempotent and reads the state back to verify it.
- **Lazy menu marks**: macOS refreshes `AXMenuItemMarkChar` only while the menu is open. `Resolver.read_fresh` and `eval/checks.menu_mark` therefore reopen the menu path before reading a check mark.
- **`tools.py` is the single source of tool schemas** for both the MCP server and the eval harness. Modes: `imp` = S1 (`get_tree/click/type_text/press_key`). `forest` = S2, the same tools with the navigation outline appended to `get_tree` (an ablation). `dmi` = S3 (`get_model/declare/type_text/press_key`). `server.py` uses the `mcp` 1.x low-level `Server` API, so `mcp` is pinned `<2`.
- **Eval**: `run_eval.py` puts `eval/` on `sys.path`, so harness modules import each other as top-level (`from envs import ...`, not `eval.envs`). Tasks are YAML files (`app`, `model_dir`, shared `setup` steps, per-task `prompt`/`check`). `envs.setup_step` defines the setup vocabulary (`fresh`, `new_doc`, `type:`, `key:`, `select_all`). Checks in `checks.py` read real app state and never trust the agent's claim. TextEdit runs are wrapped in `envs.textedit_rich` because TextEdit is sandboxed (`defaults write` fails) and the Format menus are disabled in plain-text mode.
- Raw outputs go to `results/` (gitignored). Curated run logs are committed under `docs/results/`.

## Repo notes

- All work lives on `feature/dev`. `main` still holds only the initial README commit; PR #1 was merged into `feature/dev`.
- `origin/aiden-dev` is an **unmerged, separate restructure** (`src/macdmi/{ax,model,runtime}/`, matching upstream DMI's forest schema and serialization, upstream conformance tests). It is incompatible with the layout on `feature/dev`. Don't mix code between the two without asking.
- Some numbers in `.claude/skills/run-macdmi/SKILL.md` are stale (the "Verification status" node counts, and "MCP not run over a real client"). `docs/RESULTS.md` has the current figures. `docs/RUNNING.md` hard-codes an old repo path.
