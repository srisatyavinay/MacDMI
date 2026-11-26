"""Isolated, resettable app state for each run (proposal section 6)."""
from __future__ import annotations

import contextlib
import subprocess

from macdmi.extract import snapshot


def _defaults(*args) -> str:
    r = subprocess.run(["defaults", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _press(app, role, label, hint=None):
    for cid, c in (snap := snapshot(app)).controls.items():
        if c.role == role and c.label == label and (hint is None or c.path_hint == hint):
            return snap.nodes[cid].press()
    return False


def textedit_new_doc_format(app, rich: bool | None = None) -> bool:
    """Read (and optionally set) Settings > New Document > Format via the UI. Returns True if it was Rich text.

    TextEdit is sandboxed, so `defaults write` cannot change its preferences; the UI is the reliable route."""
    app.launch()
    if not _press(app, "MenuItem", "Settings…"):
        raise RuntimeError("TextEdit Settings… menu item not found")
    app.wait(1.0)
    _press(app, "RadioButton", "New Document")  # make sure the right tab is showing
    app.wait(0.5)
    radios = {c.label: c for c in snapshot(app).controls.values() if c.role == "RadioButton" and c.label in ("Rich text", "Plain text")}
    if len(radios) != 2:
        raise RuntimeError("Rich text / Plain text radio buttons not found in Settings")
    was_rich = radios["Rich text"].value in (1, 1.0, True)
    if rich is not None and rich != was_rich:
        _press(app, "RadioButton", "Rich text" if rich else "Plain text")
        app.wait(0.4)
    app.press_keys("cmd+w")
    app.wait(0.5)
    return was_rich


@contextlib.contextmanager
def textedit_rich(app):
    """New TextEdit documents are rich text (Format > Font/Text are disabled in plain text); restored on exit."""
    original = textedit_new_doc_format(app, True)
    try:
        yield
    finally:
        textedit_new_doc_format(app, original)


def discard_scratch_docs(app):
    """TextEdit restores earlier documents after a relaunch. Discard them, but only if every open one is a
    scratch doc made by a run (empty or the setup's 'hello world'); anything else raises and is left alone."""
    for _ in range(10):
        s = snapshot(app)
        if not any(c.role == "Window" for c in s.controls.values()):
            return
        texts = [str(c.value).strip().lower() for c in s.controls.values() if c.role == "TextArea"]
        if any(t not in ("", "hello world") for t in texts):
            raise RuntimeError(f"TextEdit has a non-scratch document open ({texts}); not discarding it")
        app.press_keys("cmd+w")
        app.wait(1.0)
        s = snapshot(app)
        delete = next((cid for cid, c in s.controls.items() if c.role == "Button" and c.label == "Delete"), None)
        if delete:
            s.nodes[delete].press()
            app.wait(0.8)


def setup_step(app, step: str):
    """Setup vocabulary used by task yaml files."""
    if step == "fresh":
        app.quit()
        app.launch()
        if app.bundle_id == "com.apple.TextEdit":
            discard_scratch_docs(app)
    elif step == "new_doc":
        app.press_keys("cmd+n")
        app.wait(0.8)
    elif step.startswith("type:"):
        app.type_text(step[5:])
        app.wait(0.3)
    elif step.startswith("key:"):
        app.press_keys(step[4:])
        app.wait(0.3)
    elif step == "select_all":
        app.press_keys("cmd+a")
    else:
        raise ValueError(f"unknown setup step {step!r}")


def find(app, role, label=None, hint=None):
    for c in snapshot(app).controls.values():
        if c.role == role and (label is None or c.label == label) and (hint is None or c.path_hint == hint):
            return c
    return None
