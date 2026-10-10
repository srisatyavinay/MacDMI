"""Isolated, resettable app state for each run (proposal section 6)."""
from __future__ import annotations

import contextlib
import subprocess

from macdmi.extract import snapshot


def _defaults(*args) -> str:
    r = subprocess.run(["defaults", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


@contextlib.contextmanager
def isolated_defaults(domain: str, overrides: dict):
    """Temporarily force preference keys; restore the user's originals afterwards."""
    saved = {k: _defaults("read", domain, k) or None for k in overrides}
    for k, (typ, v) in overrides.items():
        subprocess.run(["defaults", "write", domain, k, f"-{typ}", str(v)], check=True)
    try:
        yield
    finally:
        for k, old in saved.items():
            if old is None:
                subprocess.run(["defaults", "delete", domain, k], capture_output=True)
            else:
                # restore as the same scalar; booleans read back as 0/1
                typ = "int" if old.lstrip("-").isdigit() else "string"
                subprocess.run(["defaults", "write", domain, k, f"-{typ}", old], capture_output=True)


TEXTEDIT_PREFS = {"RichText": ("bool", "true"),
                  "NSShowAppCentricOpenPanelInsteadOfUntitledFile": ("bool", "false")}


def setup_step(app, step: str):
    """Setup vocabulary used by task yaml files."""
    if step == "fresh":
        app.quit()
        app.launch()
    elif step == "new_doc":
        app.press_keys("cmd+n")
        app.wait(0.8)
    elif step.startswith("type:"):
        app.type_text(step[5:])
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
