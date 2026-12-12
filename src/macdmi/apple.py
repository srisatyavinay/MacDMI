"""Run AppleScript (fixtures and checkers talk to Pages/Numbers/Keynote through their dictionaries)."""
from __future__ import annotations

import subprocess


class AppleScriptError(RuntimeError):
    pass


def run(script: str, timeout: float = 120.0) -> str:
    r = subprocess.run(["osascript", "-"], input=script, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise AppleScriptError(r.stderr.strip() or f"osascript exit {r.returncode}")
    return r.stdout.strip()


def quote(s: str) -> str:
    """AppleScript string literal."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
