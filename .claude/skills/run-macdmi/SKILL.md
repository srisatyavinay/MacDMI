---
name: run-macdmi
description: Run, test, build, crawl or drive the macdmi project (declarative macOS Accessibility interface for TextEdit/Calculator, MCP server, eval harness). Use when asked to run, start, test, smoke-test, crawl, or take a tree dump of macdmi.
---

Paths are relative to the repo root. Requires macOS 13+ and Python 3.11+. The driver is
`.claude/skills/run-macdmi/driver.py`; always call it with the project venv.

## Prerequisites
```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
```
Live runs also need the **Accessibility permission** for the app hosting the process (Terminal, VS Code, ...).
If it is not listed in System Settings, see `docs/RUNNING.md` section 2 (prompt command, the + button).
`ANTHROPIC_API_KEY` is needed only for `eval/run_eval.py`.

## Run (agent path)
1. Permission check (exit 0 = trusted, 2 = not trusted):
   ```bash
   .venv/bin/python .claude/skills/run-macdmi/driver.py check
   ```
2. Self-test, no permissions needed: runs the 19 unit tests, crawls the in-memory fake app and performs a
   declarative `set_state` on it:
   ```bash
   .venv/bin/python .claude/skills/run-macdmi/driver.py selftest
   ```
3. Live (needs step 1 to pass). All of these were run against real TextEdit/Calculator:
   ```bash
   .venv/bin/python .claude/skills/run-macdmi/driver.py tree com.apple.TextEdit --keys cmd+n
   .venv/bin/python .claude/skills/run-macdmi/driver.py crawl-textedit      # writes models/textedit/
   .venv/bin/python .claude/skills/run-macdmi/driver.py bold                # declarative set_state Bold, verified
   .venv/bin/python -m macdmi.crawler --app com.apple.calculator --out models/calculator
   ```
   Do not touch the keyboard while these run; keystrokes go to the target app.
4. MCP server and eval: see `README.md` (`python -m macdmi.server ...`, `python -m eval.run_eval ...`).

## Verification status
Run live in the authoring session (macOS, Accessibility granted): `check`, `selftest` (19 tests), `tree`,
`crawl-textedit` (542 nodes, 0 forest errors, 23 destructive items skipped), the Calculator crawl, `bold`, the
TextEdit flows (Bold + Italic + Center, Show Fonts, Settings > Plain text) and Calculator (12 x 34 = 408,
View > Scientific) through `DMI.declare`, plus the success checkers.
**Not run**: the MCP server over a real client and the LLM eval (`eval/run_eval.py`; needs `ANTHROPIC_API_KEY`).

## Gotchas
- **Menu check marks are lazy.** TextEdit refreshes `AXMenuItemMarkChar` only while the menu is open, so reading
  Bold right after pressing it returns a stale value. `Resolver.read_fresh` and `eval/checks.menu_mark` reopen the
  menu path before reading.
- **TextEdit is sandboxed:** `defaults write com.apple.TextEdit ...` fails ("Could not write domain"). Change
  settings through the Settings window (`eval/envs.textedit_new_doc_format`). In plain-text mode (often the
  default) Format > Font / Text items are disabled, so evals run inside `textedit_rich(app)`.
- Separators are `MenuItem`s with identifier `_NS:n` and no title; they are dropped.
- Real "..." openers include ones that leave the app (Services Settings..., Share > More..., AutoFill >
  Contact...). The heuristic skips those submenus (`safety.EXCLUDED_SUBMENUS`); `Show Fonts` has no "...", so pass
  `--openers "Settings…,Show Fonts"` (the driver does).
- Calculator's display is `StaticText "Edit field"`; buttons are labelled `7`, `Multiply`, `Equals`. `All Clear` and
  `Delete` are blocked by the safety list, so the eval clears with the Escape key.
- `access` on Show Fonts reports `changed: false` because the panel is not in the window list yet after 0.3 s.
- Permission belongs to the **host app**, not Python: grant it to Terminal/VS Code/Claude, then fully quit and
  reopen that app.
- The crawler and eval relaunch TextEdit/Calculator and open real menus; close unsaved work first.
- The eval/`crawl-textedit`/`bold` temporarily set TextEdit's New Document format to Rich text via its Settings
  window and restore it afterwards; a killed run leaves it changed (re-check Settings by hand).
- Destructive menu items (Save, Quit, Close, Open, ...) are never pressed: `src/macdmi/safety.py`.

## Troubleshooting
- `accessibility trusted: False` -> permission step above.
- `crawl first: ...` from `bold` -> run the crawler command to create `models/textedit/`.
