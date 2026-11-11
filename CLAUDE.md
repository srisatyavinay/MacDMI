# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

MacDMI is a macOS port of DMI (Declarative Model Interface, EuroSys '26). An LLM agent declares which control to reach, what state to set, and what to observe. Deterministic code then does the GUI navigation through macOS Accessibility (`AXUIElement`), instead of Windows UI Automation. The evaluation replicates the paper on Office for Mac (OSWorld-W single-app tasks) and extends it to Pages, Numbers and Keynote. The repo will be published with a paper, so keep it clean.

## Working rules (from the user)

- **Ask, don't assume.** When anything is unclear (parameters the paper leaves open, app behaviour, evaluation choices), ask the user before deciding. Record open decisions in `docs/OS_DIFFERENCES.md`.
- **No fallbacks or bypasses.** If an AX capability is missing, raise a structured error; don't silently degrade. The only exceptions are robustness behaviours the paper itself specifies (fuzzy matching, retries, the GUI slow path in the GUI+DMI setting).
- Keep the code short, with no redundant code or unused imports. The upstream `dmi.py` is a notebook export; port its algorithms, not its leftovers.
- Every Windows→macOS difference found while coding goes into `docs/OS_DIFFERENCES.md`.

## Commands

```bash
.venv/bin/pip install -e ".[dev]"     # install (Python 3.14 venv in .venv)
.venv/bin/pytest                      # all tests
.venv/bin/pytest tests/test_x.py::name  # single test
.venv/bin/python scripts/extract_upstream_topologies.py && .venv/bin/pytest -m upstream  # conformance vs upstream Windows forests
```
The default `pytest` run excludes the `upstream` marker. Those tests need the gitignored fixtures that the extract script writes to `docs/reference/upstream_topologies/`.
API keys go in `.env` (see `.env.example`). The terminal needs macOS Accessibility and Screen Recording permission for anything that touches apps.

## Layout and architecture

- `src/macdmi/ax/`: thin AX layer (element wrapper, windows/z-order, AXObserver, CGEvent input). It replaces pywinauto/comtypes/win32gui.
- `src/macdmi/model/`: offline phase. The crawler (DFS differential capture) builds the UI Navigation Graph; then back-edge removal, cost-based externalization into a forest (main tree + shared `__SUB__` subtrees reached through `__REF__` stubs), core-depth pruning, and serialization to `name(type)(desc)_id[children]`.
- `src/macdmi/runtime/`: online phase. `commands.py` is the app-independent half of `visit`: parsing, leaf-only filtering, and strict entry-ref path resolution. The executor will do navigation and retries, plus the state/observation interactions.
- The forest schema (`nodes`/`edges` with `navigation_path`, `tree_root_id`, `is_ref`/`ref_to`, `subtree_root`/`defines`) and the id-map order match upstream exactly, so upstream Windows forests serve as test fixtures. The executor matches controls by `original_node_id`, not by unique id.
- `src/macdmi/agent/`: UFO2-style HostAgent + AppAgent, keeping UFO2's fixed 3-step overhead so step counts compare directly with the paper's Table 3. Three settings: S1 GUI-only (labelled AX tree), S2 GUI + forest in the prompt, S3 GUI+DMI.
- `src/macdmi/eval/`: task loading, programmatic checkers (ported OSWorld metrics), LLM judge, runner, analysis.
- `configs/apps/*.yaml`: per-app bundle id, crawl blocklist, contexts, prune rules. `topologies/<app>/<version>/`: published crawl outputs.

## Reference material (gitignored, `docs/reference/`)

- `DMI.pdf`: the paper. `CSE585_Project_Proposal.pdf`: the course proposal (RQ1–RQ3).
- `repomix-output-dmi-interface-DMI.md`: a ~7 MB dump of the upstream Windows code. Don't read it whole; `grep -n "^## File: <path>"` and read that range. The DMI logic is in `ufo/automator/ui_control/dmi.py`, and the prompts are in `ufo/prompts/share/base/` and `ufo/prompts/apps/*/api.yaml`. The upstream release has **no** crawler, forest builder, pruning or OSWorld runner; those are reimplemented from the paper (§3.2, §3.3, §4.1, §4.2).
