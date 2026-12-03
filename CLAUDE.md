# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository. `AGENTS.md` points other coding agents here, so this file is the single source of agent guidance.

## Project

MacDMI is a macOS port of DMI (Declarative Model Interface, EuroSys '26). An LLM agent declares which control to reach, what state to set, and what to observe. Deterministic code then does the GUI navigation through macOS Accessibility (`AXUIElement`), instead of Windows UI Automation. The repo will be published with a paper, so keep it clean.

**Current scope (user decision, 2026-11-30):**
- **Apps:** Pages, Numbers and Keynote only (version 16.0; bundle IDs `com.apple.Pages`, `com.apple.Numbers`, `com.apple.Keynote`). No Microsoft apps.
- **Evaluation:** a scaled-down version of the paper's §5 answering the proposal's RQ1–RQ3: 20 tasks (`tasks/iwork.yaml`: 12 hand-written plus 8 OSWorld-W instructions, word for word), three interfaces (S1 GUI-only, S2 GUI + forest, S3 GUI+DMI). Sweep `main1` (156 runs, 2026-12-01) is history. **Final round (2026-12-03):** 12 single-surface + 18 multi-surface tasks, S1–S4 (S4: retrieved forest slice), Terra ×2 and Luna ×2, prompt v2: sweeps `final/simple` (192 runs) and `final/complex` (288); results in `docs/RESULTS.md`.
- **Models:** `openai/gpt-6.1-terra` (main, medium effort) and `openai/gpt-6-luna` (small), both through OpenRouter. Use the standard tier, pin the provider, and allow no fallbacks.
- **Hard limits:** originally **$30** of API spend in total and **6 hours** of exclusive Mac time. On 2026-12-03 the user set the final round's ceiling at **$35 of new spend** from a key usage of $4.21 (`runner --max-key-usage 39.20`); the key's own credit limit was raised to $50, and the runner stops each sweep at $27. The final round used $14.12 of the $35. Never start a paid or long-running sweep without the user's go-ahead.

## Project log (mandatory)

**Everything that is done goes into `docs/PROJECT_LOG.md`**: code changes, findings, decisions, experiments, crawls and eval runs.
- Add the entry before you finish a task or make a commit. Newest entries go at the bottom of the timeline.
- Use the entry template at the top of the log: date, author, branch/commit, what was done, why, files touched, how it was verified, and open items.
- Every decision the user makes goes into the log's **Decisions** list, with its date.
- Every Windows→macOS difference also goes into `docs/OS_DIFFERENCES.md`.
- Manual effort (blocklists, contexts, fixes to crawls) goes into `docs/results/manual_effort.csv`; it is RQ1 data.

**Evaluation logging:** every number, table and figure in the report must be computed from logged data by `macdmi.eval.analysis`. Never type a result into the report by hand.

## Working rules (from the user)

- **Ask, don't assume.** When anything is unclear (parameters the paper leaves open, app behaviour, evaluation choices), ask the user before deciding. Record open decisions in `docs/OS_DIFFERENCES.md`.
- **No fallbacks or bypasses.** If an AX capability is missing, raise a structured error; don't silently degrade. The only exceptions are robustness behaviours the paper itself specifies (fuzzy matching, retries, the GUI slow path in the GUI+DMI setting). Failed `kAXErrorFailure` reads are *recorded*, not hidden (user decision; see OS_DIFFERENCES §1).
- Keep the code short, with no redundant code or unused imports. The upstream `dmi.py` is a notebook export; port its algorithms, not its leftovers.

## Commands

Run from the repo root. **Prefix module commands with `PYTHONPATH=src`:** the repo lives in iCloud Drive, which re-sets the macOS `hidden` flag on the editable-install `.pth` file, and Python 3.13+ skips hidden `.pth` files. pytest sets the path itself.

```bash
/opt/homebrew/bin/python3.14 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest                          # unit + fake-app tests (no permissions needed)
.venv/bin/pytest tests/test_runtime.py::test_visit_navigates_hidden_control   # single test
git clone --depth 1 https://github.com/dmi-interface/DMI docs/reference/DMI
.venv/bin/python scripts/extract_upstream_topologies.py && .venv/bin/pytest -m upstream   # conformance vs upstream forests

# live (takes over the Mac: quits/relaunches the app, sends keystrokes; don't touch the keyboard)
PYTHONPATH=src .venv/bin/python -m macdmi.model.build pages [--budget 600]   # crawl -> topologies/pages/16.0/ (no --budget: no time cap)
PYTHONPATH=src .venv/bin/python -m macdmi.model.build pages --republish    # re-apply configs/apps rules to the stored crawl, no app
PYTHONPATH=src .venv/bin/python -m macdmi.model.build pages --resume       # continue a stored crawl; probed top-level candidates are skipped
PYTHONPATH=src .venv/bin/python scripts/verify_checkers.py               # every checker fails on the fixture, passes when solved
PYTHONPATH=src .venv/bin/python -m macdmi.model.stability pages           # RQ1 stability -> stability/pages/<cond>/
PYTHONPATH=src .venv/bin/python -m macdmi.eval.runner --plan pilot --sweep dry --dry-run   # whole pipeline, scripted LLM, $0
PYTHONPATH=src .venv/bin/python -m macdmi.eval.runner --plan smoke --sweep smoke1         # paid: needs OPENROUTER_API_KEY in .env
PYTHONPATH=src .venv/bin/python -m macdmi.eval.failures main1             # RQ3: judge proposes failure labels
PYTHONPATH=src .venv/bin/python -m macdmi.eval.analysis main1             # all tables/figures -> results/report_main1/
PYTHONPATH=src .venv/bin/python scripts/walkthrough.py smoke1             # every prompt, image, reply, action of a sweep -> results/smoke1/WALKTHROUGH.md
PYTHONPATH=src .venv/bin/python -m macdmi.eval.analysis --crawl-only      # RQ1 crawl tables -> docs/results/crawl_summary.md
PYTHONPATH=src .venv/bin/python -m macdmi.eval.analysis final/complex --paper paper/generated --paper-tag Complex   # paper outputs (also final/simple ... --paper-tag Simple)
cd paper && tectonic macdmi.tex                                          # project report PDF (acmart, IEEE refs)
.venv/bin/python paper/poster/build_poster.py                            # 30x40 in poster from the course template -> paper/poster/macdmi_poster.pptx
PYTHONPATH=src .venv/bin/python paper/poster/poster_figures.py           # final-round poster charts -> paper/poster/figures/ (for macdmi_poster_final.pptx)
PYTHONPATH=src .venv/bin/python -m macdmi.server pages                    # MCP server (stdio)
```

- Plans in `eval/runner.py`: `smoke` (3 runs: one task in S1, S2, S3 with Terra), `pilot` (6), `main` (156, in priority blocks), `terra_none` (optional). Sweeps resume: finished `run_id`s are skipped. Excluded attempts (`excluded: true`, e.g. `__harness1`) are kept but left out of the analysis.
- Every reset clears the iWork recent-fonts list (`env.clear_recent_fonts`; needs Full Disk Access for the host app). Before checking, the runner closes menus and popovers the agent left open.
- Live work needs Accessibility, Screen Recording and Automation permission for the host app. Screenshots fail inside the Claude Code Bash sandbox (`screencapture` "could not create image"); run them with the sandbox disabled.
- `.claude/skills/run-macdmi/driver.py` is a stateless CLI for poking a live app (tree, find, press, set, ss).

## Layout and architecture

- `src/macdmi/ax/`: the AX layer, replacing pywinauto/comtypes/win32gui.
  - `element.py`: wrapper; reads take an optional `errors` dict that records `kAXErrorFailure`.
  - `app.py`: launch/quit/activate; front-most is read from CGWindowList.
  - `input.py`: CGEvent keys and mouse, screenshots.
  - `snapshot.py`: controls with the paper's identifiers, tagged by surface; `topmost()`.
- `src/macdmi/env.py` + `apple.py`: per-run reset. AppleScript builds the fixture document; setup steps include keys, press, select a canvas object, select paragraphs, resize, and AppleScript.
- `src/macdmi/model/`: offline phase.
  - `crawl.py`: DFS differential capture with blocklist, contexts, undo-based state restore and full resets.
  - Then `forest.py` (back-edge removal and cost-based externalization into a main tree plus `__SUB__`/`__REF__` shared subtrees), `prune.py` (core depth plus collapse list) and `serialize.py`.
  - `build.py` runs the pipeline and writes topologies plus RQ1 metrics; `stability.py` runs the RQ1 stability experiment.
- `src/macdmi/runtime/`: online phase.
  - `commands.py` parses `visit` and resolves paths.
  - `executor.py`: reverse search on the topmost surface, closing surfaces, forward walk with retries and fuzzy matching, structured errors, blocklist refusal.
  - `interfaces.py`: the state/observation declarations.
- The forest schema (`nodes`/`edges` with `navigation_path`, `tree_root_id`, `is_ref`/`ref_to`, `subtree_root`/`defines`) and the id-map order match upstream exactly. The executor matches controls by `original_node_id` (= the control identifier).
- `src/macdmi/agent/`: UFO2-style HostAgent + AppAgent (`agents.py`).
  - Fixed 3-step overhead: core steps = LLM calls − 3. The cap is 30 calls, and at most 2 HostAgent re-assignments (`REASSIGN_CAP`).
  - `observation.py`: aligned with upstream UFO2 (OS_DIFFERENCES §4b). The screen-region screenshot (window plus open menu or popover) is clean | annotated, with tags coloured by control type; only visible controls are labelled, including rows, cells and scroll bars (`snapshot(observe=True)`). The control list carries `datavalue`, with empty cells compressed. From the AppAgent's second call, the previous screenshot with the acted-on controls boxed is also sent. S3 also gets passive `get_texts`.
  - `actions.py`: GUI primitives; S3 adds `visit`, `further_query` and interfaces; `visit` can't be mixed with other APIs in one turn.
  - `prompts.py` (adapted from upstream `ufo/prompts`) and `llm.py` (OpenRouter via the `openai` SDK; `Budget`; `ScriptedLLM` for tests and dry runs).
- `src/macdmi/eval/`:
  - `tasks.py`, `checks.py`: AppleScript checkers;
  - `runner.py`: sweeps, `env.json` / `runs.jsonl` / `calls.jsonl` / `actions.jsonl`;
  - `failures.py`: the RQ3 judge writes `failure_labels.csv` for human confirmation;
  - `analysis.py`: T1–T7, F1–F3, S1, E1, D1.
- `src/macdmi/server.py`: MCP server (mcp 1.x).
- `configs/apps/`: `common.yaml` (blocklist regexes, excluded submenus, forest/serializer parameters) plus a per-app fixture, contexts and collapse list.
- Outputs: `topologies/<app>/16.0/` (published crawl outputs), `stability/`, `results/<sweep>/` (gitignored).

## Reference material

- The paper is at `docs/Windows_DMI.pdf` (currently untracked). The course proposal is on the `feature/dev` branch at `docs/CSE585_Project_Proposal.pdf`.
- `docs/reference/` (gitignored) holds the upstream clone `docs/reference/DMI` and the extracted `upstream_topologies/`.
  - DMI logic: `ufo/automator/ui_control/dmi.py` (a 5,900-line notebook export; grep for function names).
  - Prompts: `ufo/prompts/share/base/` and `ufo/prompts/apps/*/api.yaml`.
  - The upstream release has **no** crawler, forest builder, pruning or OSWorld runner; those are reimplemented from the paper (§3.2, §3.3, §4.1, §4.2).
- Other branches:
  - `feature/dev` is a separate, working but simplified MacDMI (TextEdit/Calculator) with its own `PROJECT_LOG.md`. Port from it only deliberately, and log what was ported.
  - `main` holds only the initial README.
