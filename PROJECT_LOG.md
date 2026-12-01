# Project log: MacDMI-mini (CSE 585)

Goal: port DMI, the Declarative Model Interface (Wang, Li, Chen, EuroSys '26; `docs/Windows_DMI.pdf`), from Windows/Office (UI Automation) to macOS (Accessibility / `AXUIElement`). The project proposal is in `docs/CSE585_Project_Proposal.pdf`. It defines three research questions:
- RQ1: build cost, coverage and stability;
- RQ2: efficiency of S1 AX-Imp vs S2 Forest vs S3 MacDMI, with the model held fixed;
- RQ3: failure analysis.

Team: Aiden Dsouza, Arshdeep Singh, Samir Khanna, Sri Satya Vinay Venneti.

This log is reconstructed from the git history up to `5b88f5d` (2026-11-25). Add new entries at the bottom of the timeline.

---

## Timeline

### 2026-10-07 · `5680d21` Initialize README (Sri Satya Vinay Venneti)
Empty repo with a one-line README.

### 2026-10-09 · `8d97fb3` Implement the DMI framework (Sri Satya Vinay Venneti)
First end-to-end slice, following the design in `docs/PLAN.md` (added in this commit). Decisions recorded there:
- Python 3.11 with pyobjc rather than Swift.
- TextEdit and Calculator as the two apps.
- The menu bar is the navigation seed. It is the macOS analogue of the Office ribbon.
- S0 (screenshot baseline) is deferred.

Added:
- `src/macdmi/ax.py`: thin AX wrapper. Its duck-typed Node/App interfaces let everything above it run against a fake UI.
- `extract.py`: control model with stable 8-hex IDs (a hash of bundle, ancestor chain, role, label and sibling index) and a compact `[id] Role "label"` renderer.
- `safety.py`: denylist of destructive labels.
- `crawler.py`: reads the menu tree without pressing anything, then opens "…" items to discover dialog controls. Output is `graph.json`.
- `graph.py`: Dijkstra-based forest (`reveal` edges cost 1, `contains` edges are free), so each control has exactly one path. Also writes `forest.json`, an `alt_paths` hook, and `validate()`.
- `resolver.py`: re-finds controls by ID in fresh snapshots, walks the path, and raises structured `DMIError` codes.
- `dmi.py`: `access` / `set_state` / `observe`, plus batched `declare`.
- `tools.py` and `server.py`: one tool-schema source for three modes, `imp` (S1), `forest` (S2) and `dmi` (S3), served over MCP stdio.
- `eval/`:
  - `agent.py`: Anthropic tool-use loop that logs LLM calls, tokens and latency;
  - `run_eval.py`;
  - `report.py`;
  - `checks.py`: checks read from real app state;
  - `envs.py`: setup steps;
  - task YAMLs for TextEdit (5 tasks) and Calculator (3 tasks), in 4 tiers.
- `tests/fakeui.py`: an in-memory TextEdit-like app. `tests/test_macdmi.py` holds the unit tests: ID stability, safety, crawl, forest invariants, resolver errors, DMI, toolsets, and the agent loop with a stub client.
- First TextEdit model in `models/textedit/`.

State: verified only against the fake UI. The real AX layer had not been run yet.

### 2026-10-09 · `9f10f03` Add `docs/RUNNING.md` (Sri Satya Vinay Venneti)
Setup, the Accessibility-permission troubleshooting flow (the permission belongs to the host app, not Python), and a step-by-step live test sequence.

### 2026-10-09 · `f338a1e` "Refactor code structure…" (Sri Satya Vinay Venneti)
Despite the title, this is the **first live bring-up on a real Mac**, with the fixes it needed:
- **Lazy menu marks.** macOS refreshes `AXMenuItemMarkChar` only while the menu is open. Added `Resolver.read_fresh`, which reopens the menu path before reading. `set_state` and `observe` use it, and so does `checks.menu_mark`.
- **TextEdit is sandboxed**, so `defaults write` fails. The eval's preference isolation through `defaults` was replaced with `envs.textedit_new_doc_format` / `textedit_rich`, which switch Settings > New Document to Rich text through the UI and restore it afterwards. The plain-text task check changed from `defaults_equals` to a new `radio_selected` check.
- **Crawler:**
  - added an `--openers` allowlist, because `Show Fonts` has no "…";
  - added `safety.EXCLUDED_SUBMENUS` (Services, Share, AutoFill, Open Recent, …), whose "…" items leave the app;
  - tab exploration is now restricted to controls inside a TabGroup/Toolbar (`Control.in_tabs`).
- **Extraction:** menu separators (untitled `_NS:n` items) are dropped.
- **Calculator:** the display is `StaticText "Edit field"`. The setup adds `key:escape` to clear, because `All Clear` is on the denylist.
- First Calculator model. TextEdit was re-crawled.
- Added the `.claude/skills/run-macdmi/` skill and `driver.py` (`check`, `selftest`, `tree`, `crawl-textedit`, `bold`).

State after this commit:
- Verified live: extraction, crawler, forest, resolver, and the `access`/`set_state`/`observe` flows (Bold + Italic + Centre, Show Fonts, Settings > Plain text, Calculator 12×34, View > Scientific). The success checks were also verified.
- Not run yet: the MCP server against a real client, and the LLM eval.

### 2026-10-12 · `origin/aiden` `4043963` App activation + Calculator display fix (Aiden Dsouza), not merged directly
- `activateWithOptions_` is ignored on recent macOS. Added a fallback to `open -b <bundle>`.
- Calculator display check fallback: newer Calculator labels the display with its own value.
- Re-crawled models.

These fixes were later applied to the main line in `27a05ea`.

### 2026-11-11 · `origin/aiden-dev` `472f272` Separate restructure (Aiden Dsouza), unmerged
A **parallel, incompatible restructure** that follows the upstream DMI code more closely. It aims to replicate the paper on Office for Mac (OSWorld-W) and extend it to Pages, Numbers and Keynote. It adds:
- `src/macdmi/{ax,model,runtime}/`: forest with cost-based externalization and `__SUB__`/`__REF__` subtrees, core-depth pruning, a serializer byte-identical to upstream, and `visit` command parsing;
- upstream conformance tests (`pytest -m upstream`);
- `docs/OS_DIFFERENCES.md`, which tracks the UIA→AX differences;
- its own `CLAUDE.md` with working rules ("ask, don't assume", "no fallbacks").

It has no crawler, executor or eval yet, and it is not merged into `main` or `feature/dev`.

### 2026-11-25 · `27a05ea` (PR #1, merged into `feature/dev` as `5f4b56c`) Manual-agent eval, proposal audit, real-Mac fixes (Samir Khanna)
- **Eval.** All 8 tasks were run under S1, S2 and S3, one repeat each: **24/24 succeeded**. With no API key available, a coding agent played the LLM through the new `eval/agent_cli.py` (`begin` / `call` / `end`, one tool call per invocation). Logs are in `docs/results/manual_agent_run.jsonl`. One run was invalidated by the label mismatch below and kept in `discarded_invalid_run.jsonl`.
- **Fixes:**
  - Pinned `mcp>=1.2,<2`: `server.py` uses the 1.x API and crashed on a fresh install. The MCP server was then **verified over a real MCP client** in all three modes.
  - Applied the `aiden` activation fallback and the Calculator display check.
  - TextEdit window restoration reopened old docs after a relaunch. Added `envs.discard_scratch_docs` to the `fresh` setup step. It refuses to discard anything that isn't a scratch doc.
  - The British locale uses "Centre". Task labels were updated, both apps were re-crawled on this Mac, and the Open Recent file names were scrubbed from the committed model.
- Added `docs/RESULTS.md` with the results and a proposal checklist.

### 2026-11-25 · `5b88f5d` Finalize `docs/RESULTS.md` (Samir Khanna)
`RESULTS.md` was rewritten as the final deliverable.

---

## Current results (from `docs/RESULTS.md`)

| | S1 Imp | S2 Forest | S3 DMI |
|---|---|---|---|
| Success | 8/8 | 8/8 | 8/8 |
| Mean tool calls (total) | 4.1 (33) | 3.4 (27) | 2.0 (16) |

- S3 always takes 2 calls: `get_model` + one batched `declare`.
- Savings against S1 are largest on deep-navigation tasks (−60%) and stateful tasks (−67%).
- The forest alone (S2) cuts calls by 17%; the declarative interface (S3) cuts them by 51%. This matches the paper's finding that the interface matters more than the forest.
- No structured errors were raised in the 24 runs.

Build metrics (RQ1):

| App | Nodes | Menu items | Window controls | Destructive items skipped | Crawl time | Forest errors |
|---|---|---|---|---|---|---|
| TextEdit | 447 | 238 | 209 | 19 | 14.3 s | 0 |
| Calculator | 118 | 93 | 25 | 7 | 2.2 s | 0 |

ID stability (uncontrolled): 80% of TextEdit IDs and 89% of Calculator IDs were unchanged across machine/locale. IDs stayed stable across relaunches.

## Open gaps vs. the proposal and the paper

Some of these are listed in `README.md` "Status"; the others were found by comparing the code with the proposal and the paper.
- **The LLM eval through the API has not been run** (it needs `ANTHROPIC_API_KEY`). There are no token or latency numbers yet, and only 1 repeat instead of 3. The manual-agent runs count tool calls, not real LLM behaviour.
- **S0** (screenshot baseline) is not implemented. It is optional in the proposal.
- **RQ1:**
  - coverage against a manual walk of the apps is not measured;
  - manual effort is not quantified;
  - there is no controlled stability experiment (re-crawl after a setting, language or window-size change, then diff the IDs).
- **Scope:**
  - 2 apps and 8 tasks;
  - one level of dialog/tab exploration;
  - `alt_paths` fallback is not used by the resolver;
  - `get_model` sends the full outline (no core-topology pruning or `further_query` as in the paper, §3.3);
  - `set_state` covers booleans, text values and pop-ups only. There are no scroll or text-selection primitives like the paper's.
- **Stale docs:**
  - `.claude/skills/run-macdmi/SKILL.md` "Verification status" still says the MCP server was not run over a real client, and quotes old crawl counts (542 nodes, 23 skipped);
  - `docs/RUNNING.md` hard-codes an old repo path.
