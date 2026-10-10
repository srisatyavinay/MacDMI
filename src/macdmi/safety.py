"""Protection against destructive controls (proposal section 6)."""
from __future__ import annotations

import re

# Matched against the control label, case-insensitively, as whole words.
DENY_WORDS = [
    "quit", "close", "close all", "delete", "erase", "trash", "move to trash", "save", "save as",
    "print", "share", "log out", "restart", "shut down", "empty", "reset", "clear",
    "send", "export", "revert", "open", "duplicate", "rename", "move to", "lock", "force quit",
    "sleep", "hide", "minimize",
]
_RX = re.compile(r"\b(" + "|".join(re.escape(w) for w in DENY_WORDS) + r")\b", re.I)


# Passive widgets are never "destructive" (e.g. the "Open and Save" settings tab).
SAFE_ROLES = {"RadioButton", "Tab", "CheckBox", "StaticText", "TextField", "TextArea",
              "MenuBarItem", "Window", "Slider", "PopUpButton", "ComboBox"}


def is_destructive(label: str, role: str | None = None, extra: list[str] | None = None) -> bool:
    label = (label or "").strip()
    if not label or role in SAFE_ROLES:
        return False
    if _RX.search(label):
        return True
    return any(x.lower() in label.lower() for x in (extra or []))


# Submenus whose "..." items leave the target app (System Settings, Contacts, Passwords, share targets)
# or are dynamic lists; the crawler does not open anything below them.
EXCLUDED_SUBMENUS = {"Services", "Share", "AutoFill", "Open Recent", "Insert from iPhone or iPad", "Revert To"}


def excluded_path(path_hint: str) -> bool:
    return any(part.strip() in EXCLUDED_SUBMENUS for part in (path_hint or "").split(">"))
