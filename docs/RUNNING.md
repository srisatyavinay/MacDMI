# Running and testing MacDMI-mini

All commands run from the repo root: `/Users/srisatyavinay/Documents/Code/github/cse585_project`.

## 1. One-time setup

1. **Accessibility permission** (see section 2 if the app is missing from the list).
   System Settings → Privacy & Security → Accessibility → enable the app that launches Python
   (Terminal, iTerm, VS Code, or the Claude desktop app). Fully quit (Cmd+Q) and reopen it afterwards.
2. No other permission should be needed: apps are launched with `open -b` and keystrokes are sent
   with CGEvent, so Automation and Screen Recording are not used.
   If keystrokes (`cmd+n`, typing) do nothing, also add the same app under **Input Monitoring**.
3. **API key** (only for the LLM eval): `export ANTHROPIC_API_KEY=...`
4. **Dependencies**: already in `.venv`. Rebuild with `.venv/bin/pip install -e '.[dev]'` if needed.

## 2. Accessibility permission: app not visible in the list

Try in order:

1. **Make macOS prompt for it.** Run in the terminal you will use for the project:
   ```bash
   .venv/bin/python -c "import ApplicationServices as A; print(A.AXIsProcessTrustedWithOptions({'AXTrustedCheckOptionPrompt': True}))"
   ```
   It prints `False` the first time and macOS should show a dialog or add the app to the list.
   Turn the toggle on, quit and reopen the app, run the command again: it should print `True`.
2. **Add it manually.** In the Accessibility pane click **+** (unlock if asked), press **Cmd+Shift+G**,
   enter `/Applications/Visual Studio Code.app`, add it, turn the toggle on, then Cmd+Q and reopen VS Code
   (closing the window is not enough).
3. **Use Terminal.app instead.** Run the command from step 1 in Terminal.app (or iTerm), enable it in the list,
   reopen it, and run everything from there. This is the most reliable route.
4. **Check which app owns the process.** macOS grants the permission to the app a command was launched from,
   not to Python. From the Claude desktop app's terminal, add `/Applications/Claude.app` the same way.

If the toggle is on but `trusted()` still prints `False`: fully quit and reopen the app; remove it with **−**
and add it again; or reset and retry step 1:
```bash
tccutil reset Accessibility com.microsoft.VSCode
```

## 3. Test step by step

**a. Logic tests (no permissions needed):**
```bash
.venv/bin/pytest -q
```

**b. Confirm the permission took (must print `True`):**
```bash
.venv/bin/python -c "from macdmi.ax import trusted; print(trusted())"
```

**c. First contact with the accessibility API** (most likely place to find problems):
```bash
.venv/bin/python - <<'EOF'
from macdmi.ax import MacApp
from macdmi.extract import snapshot, render
app = MacApp("com.apple.TextEdit"); app.launch(); app.press_keys("cmd+n")
print(render(snapshot(app)))
EOF
```
Expect menus and the document's text area as `[id] Role "label"` lines. Run it twice, quitting TextEdit in
between: the IDs must be identical. If output is empty or odd, the fix goes in `src/macdmi/ax.py` / `extract.py`.

**d. Crawl** (`--openers` lists menu items that open windows; without it, every "…" item outside Services/Share/AutoFill is tried. For a rich-text crawl use `driver.py crawl-textedit`.) (close important TextEdit documents first; the crawl opens real menus and windows):
```bash
.venv/bin/python -m macdmi.crawler --app com.apple.TextEdit --out models/textedit --keys cmd+n --openers "Settings…,Show Fonts"
.venv/bin/python -m macdmi.crawler --app com.apple.calculator --out models/calculator
```
Check in `graph.json`: `meta.skipped` lists Save, Quit, Close, Open; `forest_errors` is empty;
`window_controls` is above 0 (if 0, dialog exploration is not capturing the settings window).

**e. Drive the declarative interface by hand, no LLM:**
```bash
.venv/bin/python - <<'EOF'
from macdmi.ax import MacApp
from macdmi import graph as G
from macdmi.dmi import DMI
app = MacApp("com.apple.TextEdit"); app.launch(); app.press_keys("cmd+n"); app.type_text("hello"); app.press_keys("cmd+a")
g, f = G.load("models/textedit")
bold = next(i for i, n in g["nodes"].items() if n["label"] == "Bold")
print(DMI(app, f, g).declare([{"set_state": bold, "value": True}]))
EOF
```
The text should turn bold on screen. Do not touch the keyboard or switch apps while it runs.

**f. MCP server:**
```bash
.venv/bin/python -m macdmi.server --app com.apple.TextEdit --mode dmi --model-dir models/textedit
```
For Claude Desktop, add an `mcpServers` entry that runs `.venv/bin/python` with those arguments (absolute paths).
Modes: `imp` (S1), `forest` (S2), `dmi` (S3).

**g. Eval.** One task first (costs API tokens), then everything, then the report:
```bash
.venv/bin/python -m eval.run_eval --tasks te_bold --repeats 1
.venv/bin/python -m eval.run_eval --repeats 3
.venv/bin/python eval/report.py results/run.jsonl
```

## 4. While it runs

- **Do not use the Mac.** Keystrokes are sent to the target app and it must stay frontmost.
  Run `caffeinate -d` in another terminal so the display does not sleep or lock. Use one desktop Space.
- **No unsaved TextEdit work.** The harness quits and relaunches TextEdit and Calculator.
- **Safety.** The crawler never presses controls matching `src/macdmi/safety.py` (Save, Quit, Close, Open, ...).
  It still opens real windows, so do not crawl with important documents open.
- **TextEdit preferences.** TextEdit is sandboxed, so `defaults write` does not work. The eval switches
  Settings > New Document to *Rich text* through the UI (Format > Font/Text are disabled in plain text) and restores
  your original choice afterwards. If a run is killed midway, re-check that setting by hand.
- **Stopping.** Ctrl-C in the terminal; also move the mouse away since keystrokes may be queued.
- **macOS version differences.** Menu and settings labels vary between versions. If a checker cannot find
  "Bold" or "Center", update the label in `eval/tasks/*.yaml`.
