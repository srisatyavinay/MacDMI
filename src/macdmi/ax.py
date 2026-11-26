"""Thin macOS Accessibility (AXUIElement) wrapper.

Everything above this module talks to two small duck-typed interfaces, so the
crawler/resolver/DMI can be unit-tested against an in-memory fake UI
(tests/fakeui.py) and the AX layer can later be replaced (e.g. by Swift).

Node interface:   role, title, value, identifier, subrole, enabled, selected,
                  mark, children(), actions(), press(), set_value(v), focus()
App interface:    bundle_id, launch(), quit(), relaunch(), is_running(),
                  roots(), activate(), press_keys(spec), type_text(text), wait(s)
"""
from __future__ import annotations

import subprocess
import time

try:  # macOS only; unit tests use the fake UI and never touch these
    import AppKit
    import ApplicationServices as AS
    import Quartz
except ImportError:  # pragma: no cover
    AS = AppKit = Quartz = None


def trusted() -> bool:
    """True if this process has been granted the Accessibility permission."""
    return bool(AS and AS.AXIsProcessTrusted())


def _copy(el, name):
    err, val = AS.AXUIElementCopyAttributeValue(el, name, None)
    return val if err == 0 else None


def _plain(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    try:
        return float(v) if "NSNumber" in type(v).__name__ else str(v)
    except Exception:
        return str(v)


class AXNode:
    def __init__(self, el):
        self.el = el

    def _a(self, name):
        return _copy(self.el, name)

    @property
    def role(self) -> str:
        r = self._a("AXRole") or ""
        return r[2:] if r.startswith("AX") else r

    @property
    def subrole(self) -> str:
        return self._a("AXSubrole") or ""

    @property
    def title(self) -> str:
        return str(self._a("AXTitle") or self._a("AXDescription") or "")

    @property
    def value(self):
        return _plain(self._a("AXValue"))

    @property
    def identifier(self) -> str:
        return str(self._a("AXIdentifier") or "")

    @property
    def enabled(self) -> bool:
        v = self._a("AXEnabled")
        return True if v is None else bool(v)

    @property
    def selected(self) -> bool:
        return bool(self._a("AXSelected"))

    @property
    def mark(self) -> str:
        return str(self._a("AXMenuItemMarkChar") or "")

    def children(self):
        return [AXNode(c) for c in (self._a("AXChildren") or [])]

    def actions(self):
        err, names = AS.AXUIElementCopyActionNames(self.el, None)
        return [str(n) for n in names] if err == 0 and names else []

    def press(self) -> bool:
        return AS.AXUIElementPerformAction(self.el, "AXPress") == 0

    def set_value(self, v) -> bool:
        return AS.AXUIElementSetAttributeValue(self.el, "AXValue", v) == 0

    def focus(self) -> bool:
        return AS.AXUIElementSetAttributeValue(self.el, "AXFocused", True) == 0


_KEYCODES = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "o": 31, "u": 32,
    "i": 34, "p": 35, "l": 37, "j": 38, "k": 40, "n": 45, "m": 46, ",": 43, ".": 47,
    "return": 36, "enter": 36, "tab": 48, "space": 49, "delete": 51, "escape": 53, "esc": 53,
    "left": 123, "right": 124, "down": 125, "up": 126,
    "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25, "0": 29,
}


class MacApp:
    """A running macOS application addressed by bundle id."""

    def __init__(self, bundle_id: str):
        self.bundle_id = bundle_id

    # ---- lifecycle -------------------------------------------------------
    def _running(self):
        apps = AppKit.NSRunningApplication.runningApplicationsWithBundleIdentifier_(self.bundle_id)
        return apps[0] if apps else None

    def is_running(self) -> bool:
        return self._running() is not None

    def launch(self, timeout: float = 10.0):
        if not self.is_running():
            subprocess.run(["open", "-b", self.bundle_id], check=True)
        end = time.time() + timeout
        while time.time() < end:
            if self.is_running() and _copy(self._element(), "AXMenuBar") is not None:
                break
            time.sleep(0.2)
        self.activate()
        self.wait(0.5)

    def quit(self, timeout: float = 5.0):
        app = self._running()
        if not app:
            return
        app.terminate()
        end = time.time() + timeout
        while time.time() < end and self.is_running():
            time.sleep(0.1)
        if self.is_running():
            self._running().forceTerminate()
            time.sleep(0.3)

    def relaunch(self):
        self.quit()
        self.launch()

    def activate(self):
        app = self._running()
        if app:
            app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps)
            time.sleep(0.15)
            if not app.isActive():  # activateWithOptions_ is ignored on recent macOS; `open` still foregrounds
                subprocess.run(["open", "-b", self.bundle_id], check=False)
                time.sleep(0.4)

    def wait(self, seconds: float):
        time.sleep(seconds)

    # ---- tree ------------------------------------------------------------
    def _element(self):
        return AS.AXUIElementCreateApplication(self._running().processIdentifier())

    def roots(self):
        el = self._element()
        out = []
        mb = _copy(el, "AXMenuBar")
        if mb is not None:
            out.append(AXNode(mb))
        out += [AXNode(w) for w in (_copy(el, "AXWindows") or [])]
        return out

    # ---- keyboard --------------------------------------------------------
    def press_keys(self, spec: str):
        """e.g. 'cmd+shift+n', 'escape', 'return'."""
        parts = [p.strip().lower() for p in spec.split("+")]
        flags = 0
        mods = {"cmd": Quartz.kCGEventFlagMaskCommand, "command": Quartz.kCGEventFlagMaskCommand,
                "shift": Quartz.kCGEventFlagMaskShift, "alt": Quartz.kCGEventFlagMaskAlternate,
                "option": Quartz.kCGEventFlagMaskAlternate, "ctrl": Quartz.kCGEventFlagMaskControl,
                "control": Quartz.kCGEventFlagMaskControl}
        key = parts[-1]
        for m in parts[:-1]:
            flags |= mods[m]
        if key not in _KEYCODES:
            raise ValueError(f"unknown key {key!r}")
        pid = self._running().processIdentifier()
        for down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, _KEYCODES[key], down)
            Quartz.CGEventSetFlags(ev, flags)
            Quartz.CGEventPostToPid(pid, ev)
        time.sleep(0.1)

    def type_text(self, text: str):
        pid = self._running().processIdentifier()
        for ch in text:
            for down in (True, False):
                ev = Quartz.CGEventCreateKeyboardEvent(None, 0, down)
                Quartz.CGEventKeyboardSetUnicodeString(ev, len(ch), ch)
                Quartz.CGEventPostToPid(pid, ev)
            time.sleep(0.01)
