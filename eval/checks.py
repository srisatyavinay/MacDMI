"""Automatic success checks, read from the app's real state (never from the agent's claims)."""
from __future__ import annotations

from envs import _defaults, find


def _num(v) -> str:
    return str(v).replace("‎", "").replace("‭", "").replace("‬", "").replace(",", "").strip()


def menu_mark(app, hint, label, **_):
    """Read a menu item's check mark. macOS refreshes marks only while the menu is open, so open the path first."""
    from macdmi.extract import snapshot
    parts = [p.strip() for p in hint.split(">")]
    opened = 0
    for i, part in enumerate(parts):
        s = snapshot(app)
        want = "MenuBarItem" if i == 0 else "MenuItem"
        cid = next((k for k, c in s.controls.items() if c.role == want and c.label == part
                    and c.path_hint == " > ".join(parts[:i])), None)
        if cid is None or not s.nodes[cid].press():
            break
        opened += 1
        app.wait(0.3)
    s = snapshot(app)
    c = next((c for c in s.controls.values() if c.role == "MenuItem" and c.label == label and c.path_hint == hint), None)
    for _ in range(opened):
        app.press_keys("escape")
        app.wait(0.15)
    return bool(c and c.mark)


def window_open(app, title, **_):
    return find(app, "Window", title) is not None


def display_equals(app, value, **_):
    c = find(app, "StaticText", "Edit field")
    if c is None:  # newer Calculator labels the display with its own value
        from macdmi.extract import snapshot
        texts = [x for x in snapshot(app).controls.values() if x.role == "StaticText"]
        c = texts[-1] if texts else None  # after "=" the expression precedes the result
    return bool(c) and _num(c.value) == str(value)


def radio_selected(app, label, **_):
    c = find(app, "RadioButton", label)
    return bool(c) and c.value in (1, 1.0, True)


def defaults_equals(app, domain, key, value, **_):
    return _defaults("read", domain, key) == str(value)


CHECKS = {f.__name__: f for f in (menu_mark, window_open, display_equals, radio_selected, defaults_equals)}


def run_check(app, spec: dict) -> bool:
    specs = spec if isinstance(spec, list) else [spec]
    return all(CHECKS[s["name"]](app, **{k: v for k, v in s.items() if k != "name"}) for s in specs)
