---
name: run-macdmi
description: Run, launch, drive, probe, or screenshot macOS apps (Word, Pages, TextEdit, Excel, Numbers, Keynote) through MacDMI's AX layer; set up the venv, run the tests, and smoke-test the forest/serialize/visit code. Use when asked to run MacDMI, poke an app's accessibility tree, press a control, or verify a change against a live app.
---

# Run MacDMI

MacDMI is a Python library, not an app. Its live surface is the AX layer (`src/macdmi/ax/`)
reaching into a real running macOS app. The agent path is
`.claude/skills/run-macdmi/driver.py`, a stateless CLI (launch / tree / find / press / set /
ss / quit). Every call re-resolves the app by bundle id, so you just run it repeatedly.
The app-independent code (forest, serialize, `visit` parsing) is exercised directly from Python.

All paths are relative to the repo root. Verified on macOS (Darwin 27, Apple Silicon) with
Python 3.14.8, from the Claude Code VS Code extension.

## Prerequisites

- Homebrew `python3.14` (`/opt/homebrew/bin/python3.14`). The default `python3` is 3.13, which is too old.
- The process running the commands has **Accessibility** permission. Check it:
  ```bash
  .venv/bin/python -c "from ApplicationServices import AXIsProcessTrusted; print(AXIsProcessTrusted())"
  ```
- **Screen Recording** is needed only for `ss`. It works only **outside the Bash sandbox**
  (see Gotchas).

## Setup

```bash
/opt/homebrew/bin/python3.14 -m venv .venv
.venv/bin/pip install -q -e ".[dev]"
.venv/bin/pytest -q          # 22 passed, 15 deselected (the upstream tests need docs/reference/, which is gitignored)
```

## Run (agent path): the driver

zsh does not word-split `$D="... driver.py"`, so write the command out (or use `P=.claude/skills/run-macdmi/driver.py` and `.venv/bin/python $P`).

```bash
P=.claude/skills/run-macdmi/driver.py
mkdir -p probe_out                                           # gitignored; put screenshots/fixtures here
.venv/bin/python -c "import docx; d=docx.Document(); d.add_paragraph('MacDMI demo document'); d.save('probe_out/demo.docx')"

.venv/bin/python $P launch com.microsoft.Word "$PWD/probe_out/demo.docx"   # waits for an AX window (~5 s)
.venv/bin/python $P tree   com.microsoft.Word 0 -d 2                       # window 0, two levels deep
.venv/bin/python $P find   com.microsoft.Word "Insert" --role AXRadioButton  # -> 0.1.3  AXRadioButton title='Insert'
.venv/bin/python $P press  com.microsoft.Word 0.1.3                         # select the Insert ribbon tab
.venv/bin/python $P ss     com.microsoft.Word probe_out/word.png            # NEEDS sandbox disabled
.venv/bin/python $P quit   com.microsoft.Word                               # --force for dirty documents
```

Text editing (TextEdit):
```bash
printf 'hello from macdmi\n' > probe_out/demo.txt
.venv/bin/python $P launch com.apple.TextEdit "$PWD/probe_out/demo.txt"
.venv/bin/python $P find   com.apple.TextEdit "hello" --role AXTextArea     # -> 0.0.0
.venv/bin/python $P set    com.apple.TextEdit 0.0.0 "Typed via AXValue by the MacDMI driver"
.venv/bin/python $P quit   com.apple.TextEdit --force
```

Pages works the same way: `launch com.apple.Pages "$PWD/probe_out/demo.docx"` imports the docx.
The Format inspector is `find com.apple.Pages "Format" --role AXRadioButton`.

- **Paths** are dotted child indices from the application element. `0.1.3` means
  `app.children[0].children[1].children[3]`. In Word, `0` is the document window and `0.1` is the ribbon
  `AXTabGroup`. Paths are **positional**: re-run `find`/`tree` after anything that opens or closes
  a window or menu.
- `tree` prints `path  role/subrole  title= description= value= identifier=  [actions]`.
  An attribute that fails shows as `!err-25200` instead of crashing.
- After `ss`, Read the PNG to look at it. Screenshots show real user files (the Open panels
  list ~/Downloads), so keep them in `probe_out/` and never commit them.

The project's own read-only tree dump is `scripts/probe_ax.py <bundle>`, which writes
`probe_out/<bundle>.json`. It **currently crashes on every app tried** (see Gotchas).

## Direct invocation (model / runtime code)

Most changes touch `src/macdmi/model` or `src/macdmi/runtime`, which need no app:
```bash
.venv/bin/python - <<'EOF'
from macdmi.model.forest import ROOT, build_forest
from macdmi.model.serialize import SerializeConfig, build_id_map, serialize
from macdmi.runtime.commands import parse_visit, resolve_path
edges = {ROOT: ["A", "B"], "A": ["D"], "B": ["D"], "D": ["x", "y"], "x": [], "y": []}
forest = build_forest({"nodes": {u: {"name": u, "control_type": "AXButton"} for u in edges}, "edges": edges}, threshold=2)
ids = build_id_map(forest); rev = {v: k for k, v in ids.items()}
print(serialize(forest, ids, SerializeConfig({}, frozenset(), 50)))
print(resolve_path(parse_visit(f'[{{"id": {ids["x"]}, "entry_ref_id": [{ids["D__REF__2"]}]}}]')[0], forest, rev))
EOF
# root_1[A_2[D_3],B_4[D_5]]
# D_6[x_7,y_8]
# ['B', 'D__REF__2', 'x']
```

## Gotchas

- **The Claude Code Bash sandbox blocks screen capture.** Inside it, `screencapture` prints
  `could not create image from display` and `CGPreflightScreenCaptureAccess()` returns `False`.
  Run `ss` with the sandbox disabled. AX calls (tree/find/press/set) work inside the sandbox.
- **`kAXErrorFailure` (-25200) is common, and `Element.attr` raises on it.** It treats only
  Unsupported/NoValue as absent. Hits seen so far: `AXDescription` on Word elements and on TextEdit's text area,
  `AXValue` on the Open-panel sidebar outline, and action names on Word's `AXSplitter` and on Pages.
  So `scripts/probe_ax.py` dies on Word and TextEdit (`AXDescription`) and on Pages (`action names`). The driver catches the error for display only.
  Changing `Element.attr` is a design decision for the user (CLAUDE.md: no silent fallbacks).
- **TextEdit and Pages open with an "Open" panel when launched without a file, and it hides when the
  app deactivates.** Focus goes back to the editor between your shell calls, so the panel drops
  out of `AXWindows` and paths from the previous `find` go stale ("index out of range"). Always
  `launch` with a document path. Word opens a document directly, with no template gallery.
- python-docx's default template makes Word show **"Compatibility Mode"** in the title.
- Word exposes ribbon tabs as `AXRadioButton`s under `AXTabGroup description='ribbon'`, whose
  `AXValue` is the selected tab *element*. The body of the active tab is the `AXScrollArea` "<Tab> Tab Commands".
- Some actions are raw strings, e.g. `'Name:Remove from toolbar\nTarget:0x0\nSelector:(null)'`
  (Word toolbar, Pages toolbar segments). They aren't standard AX actions.
- `quit` without `--force` on a modified document raises a save sheet and the app stays running.
  Use `--force` for scratch documents.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `screencapture failed - outside the Bash sandbox?` | Re-run `ss` with the sandbox disabled. |
| `path 0.0.8: step 2 index 8 out of range` | The window hid or changed; `windows` + `find` again. If it's an Open panel, relaunch with a file. |
| `AX error -25200 on AXDescription` from `probe_ax.py` | Known; see Gotchas. Use the driver's `tree` to inspect instead. |
| `expected 1 running instance of X, found 0` | The app isn't running; `launch` it. |
| `no such file or directory: .venv/bin/python .claude/...` | zsh doesn't split `$D`; use `.venv/bin/python $P`. |
