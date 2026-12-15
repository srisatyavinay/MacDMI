"""Automatic success checks: read the document's real state through AppleScript (never the agent's claim)."""
from __future__ import annotations

import re
import subprocess

from .. import apple

APP_NAMES = {"pages": "Pages", "numbers": "Numbers", "keynote": "Keynote"}


def read(app_key: str, expr: str) -> str:
    return apple.run(f'tell application "{APP_NAMES[app_key]}" to tell front document to get {expr}', timeout=30)


def _num(s: str) -> float | None:
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def holds(op: str, observed: str, expect) -> bool:
    if op == "equals":
        return observed.strip() == str(expect)
    if op == "contains":
        return str(expect).lower() in observed.lower()
    if op == "all_contain":
        items = [x.strip() for x in observed.split(",") if x.strip()]
        return bool(items) and all(str(expect).lower() in x.lower() for x in items)
    if op == "same_items":  # the same items in any order (e.g. slide titles after duplicating)
        return sorted(x.strip() for x in observed.split(",")) == sorted(str(x) for x in expect)
    if op == "all_num_eq":  # every item of a list equals the number (e.g. font sizes "14.0, 14.0")
        items = [_num(x) for x in observed.split(",") if x.strip()]
        return bool(items) and all(v is not None and abs(v - float(expect)) < 1e-6 for v in items)
    if op == "num_eq":
        v = _num(observed)
        return v is not None and abs(v - float(expect)) < 1e-6
    if op == "red":  # AppleScript colors are 16-bit {r, g, b}
        nums = [int(x) for x in re.findall(r"\d+", observed)][:3]
        return len(nums) == 3 and nums[0] >= 45000 and nums[1] <= 20000 and nums[2] <= 20000
    raise ValueError(f"unknown check op {op!r}")


def run_checks(app_key: str, checks: list[dict]) -> dict:
    """{"success": bool, "details": [{script, op, expect, observed, ok}]}; a script error fails the check."""
    details = []
    for c in checks:
        try:
            observed = read(app_key, c["script"])
            ok = holds(c["op"], observed, c.get("expect"))
        except apple.AppleScriptError as e:
            observed, ok = f"ERROR: {e}", False
        except subprocess.TimeoutExpired:  # the agent left a modal dialog or menu open: the check fails
            observed, ok = "ERROR: AppleScript timed out (a modal dialog or open menu blocks the app)", False
        details.append({**c, "observed": observed, "ok": ok})
    return {"success": all(d["ok"] for d in details), "details": details}
