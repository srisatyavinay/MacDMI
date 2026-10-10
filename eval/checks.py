"""Automatic success checks, read from the app's real state (never from the agent's claims)."""
from __future__ import annotations

from envs import _defaults, find


def _num(v) -> str:
    return str(v).replace("‎", "").replace("‭", "").replace("‬", "").replace(",", "").strip()


def menu_mark(app, hint, label, **_):
    c = find(app, "MenuItem", label, hint)
    return bool(c and c.mark)


def window_open(app, title, **_):
    return find(app, "Window", title) is not None


def display_equals(app, value, **_):
    c = find(app, "StaticText", "main display")
    return bool(c) and _num(c.value) == str(value)


def defaults_equals(app, domain, key, value, **_):
    return _defaults("read", domain, key) == str(value)


CHECKS = {f.__name__: f for f in (menu_mark, window_open, display_equals, defaults_equals)}


def run_check(app, spec: dict) -> bool:
    specs = spec if isinstance(spec, list) else [spec]
    return all(CHECKS[s["name"]](app, **{k: v for k, v in s.items() if k != "name"}) for s in specs)
