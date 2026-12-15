"""Synthetic keyboard and mouse input (CGEvent) and window screenshots.

Replaces pywinauto's type_keys / click_input. Keys use a `cmd+shift+n` grammar (Cmd where Windows
uses Ctrl); see OS_DIFFERENCES §5.
"""
from __future__ import annotations

import subprocess
import time

import Quartz

_KEYCODES = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12,
    "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23,
    "=": 24, "9": 25, "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34,
    "p": 35, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46,
    ".": 47, "`": 50, "return": 36, "enter": 36, "tab": 48, "space": 49, "delete": 51, "backspace": 51,
    "escape": 53, "esc": 53, "forwarddelete": 117, "home": 115, "end": 119, "pageup": 116,
    "pagedown": 121, "left": 123, "right": 124, "down": 125, "up": 126,
    **{f"f{i}": c for i, c in enumerate((122, 120, 99, 118, 96, 97, 98, 100, 101, 109, 103, 111), start=1)},
}
_MODS = {
    "cmd": Quartz.kCGEventFlagMaskCommand, "command": Quartz.kCGEventFlagMaskCommand,
    "shift": Quartz.kCGEventFlagMaskShift, "alt": Quartz.kCGEventFlagMaskAlternate,
    "option": Quartz.kCGEventFlagMaskAlternate, "ctrl": Quartz.kCGEventFlagMaskControl,
    "control": Quartz.kCGEventFlagMaskControl, "fn": Quartz.kCGEventFlagMaskSecondaryFn,
}


def parse_keys(spec: str) -> tuple[int, int]:
    """'cmd+shift+n' -> (keycode, flags). Raises ValueError on unknown keys or modifiers."""
    parts = [p.strip().lower() for p in spec.split("+")]
    if spec.endswith("++"):  # the '+' character itself is shift+'='
        parts = parts[:-2] + ["shift", "="]
    *mods, key = parts
    unknown = [m for m in mods if m not in _MODS]
    if unknown or key not in _KEYCODES:
        raise ValueError(f"unknown key spec {spec!r}")
    flags = 0
    for m in mods:
        flags |= _MODS[m]
    return _KEYCODES[key], flags


def press_keys(pid: int, spec: str, repeat: int = 1) -> None:
    code, flags = parse_keys(spec)
    for _ in range(repeat):
        for down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, code, down)
            Quartz.CGEventSetFlags(ev, flags)
            Quartz.CGEventPostToPid(pid, ev)
        time.sleep(0.05)
    time.sleep(0.1)


def type_text(pid: int, text: str) -> None:
    for ch in text:
        if ch == "\n":
            press_keys(pid, "return")
            continue
        for down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, 0, down)
            Quartz.CGEventKeyboardSetUnicodeString(ev, len(ch), ch)
            Quartz.CGEventPostToPid(pid, ev)
        time.sleep(0.01)


def _mouse(kind, x, y, button=Quartz.kCGMouseButtonLeft, clicks=1):
    ev = Quartz.CGEventCreateMouseEvent(None, kind, (x, y), button)
    Quartz.CGEventSetIntegerValueField(ev, Quartz.kCGMouseEventClickState, clicks)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)


def click(x: float, y: float, button: str = "left", double: bool = False) -> None:
    """Global mouse click at screen point (x, y) in points (top-left origin)."""
    right = button == "right"
    btn = Quartz.kCGMouseButtonRight if right else Quartz.kCGMouseButtonLeft
    down = Quartz.kCGEventRightMouseDown if right else Quartz.kCGEventLeftMouseDown
    up = Quartz.kCGEventRightMouseUp if right else Quartz.kCGEventLeftMouseUp
    _mouse(Quartz.kCGEventMouseMoved, x, y)
    for n in (1, 2) if double else (1,):
        _mouse(down, x, y, btn, n)
        _mouse(up, x, y, btn, n)
    time.sleep(0.1)


def drag(x1: float, y1: float, x2: float, y2: float, steps: int = 12) -> None:
    _mouse(Quartz.kCGEventMouseMoved, x1, y1)
    _mouse(Quartz.kCGEventLeftMouseDown, x1, y1)
    for i in range(1, steps + 1):
        _mouse(Quartz.kCGEventLeftMouseDragged, x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps)
        time.sleep(0.01)
    _mouse(Quartz.kCGEventLeftMouseUp, x2, y2)
    time.sleep(0.1)


def scroll(x: float, y: float, dy: int, dx: int = 0) -> None:
    """Wheel scroll at (x, y); positive dy scrolls up (lines)."""
    _mouse(Quartz.kCGEventMouseMoved, x, y)
    ev = Quartz.CGEventCreateScrollWheelEvent(None, Quartz.kCGScrollEventUnitLine, 2, dy, dx)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
    time.sleep(0.1)


def window_id(pid: int, frame: tuple[float, float, float, float]) -> int:
    """CGWindowID of the on-screen window of `pid` whose bounds match `frame` (AX frame, points)."""
    best, best_d = None, None
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID):
        if w["kCGWindowOwnerPID"] != pid:
            continue
        b = w["kCGWindowBounds"]
        d = abs(b["X"] - frame[0]) + abs(b["Y"] - frame[1]) + abs(b["Width"] - frame[2]) + abs(b["Height"] - frame[3])
        if best_d is None or d < best_d:
            best, best_d = w["kCGWindowNumber"], d
    if best is None:
        raise LookupError(f"no on-screen window for pid {pid}")
    return best


def screenshot_region(rect: tuple[float, float, float, float], out: str) -> str:
    """PNG of a screen region in global points (what is on screen there: the window and any menu or
    popover over it, as UFO2 captures its app window). Needs Screen Recording permission."""
    x, y, w, h = (round(v) for v in rect)
    r = subprocess.run(["screencapture", "-x", f"-R{x},{y},{w},{h}", out], capture_output=True)
    if r.returncode:
        raise PermissionError(f"screencapture failed ({r.stderr.decode().strip()}); is Screen Recording granted?")
    return out


def screenshot(pid: int, frame: tuple[float, float, float, float], out: str) -> str:
    """PNG of one window (needs Screen Recording permission). Returns the path."""
    r = subprocess.run(["screencapture", "-x", "-o", "-l", str(window_id(pid, frame)), out], capture_output=True)
    if r.returncode:
        raise PermissionError(f"screencapture failed ({r.stderr.decode().strip()}); is Screen Recording granted?")
    return out
