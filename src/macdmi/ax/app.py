"""A running macOS application addressed by bundle id (launch, quit, activate, windows)."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

import Quartz
from AppKit import NSRunningApplication

from .element import AXError, Element


class App:
    def __init__(self, bundle_id: str):
        self.bundle_id = bundle_id

    def _running(self):
        apps = NSRunningApplication.runningApplicationsWithBundleIdentifier_(self.bundle_id)
        return apps[0] if apps else None

    def is_running(self) -> bool:
        return self._running() is not None

    @property
    def pid(self) -> int:
        app = self._running()
        if app is None:
            raise LookupError(f"{self.bundle_id} is not running")
        return app.processIdentifier()

    def element(self) -> Element:
        return Element.application(self.bundle_id)

    def launch(self, file: str | None = None, timeout: float = 60.0, reopen: bool = True) -> None:
        """Open the app (optionally a document) and wait until it exposes an AX window; with a
        document, until a window titled like the document is up. `reopen=False` only brings the app
        up and waits for a document it already has open."""
        subprocess.run(["open", "-b", self.bundle_id, *([file] if file and reopen else [])], check=True)
        want = {Path(file).stem, Path(file).name} if file else None  # titles may include the extension
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_running():
                try:
                    titles = [w.attr("AXTitle") for w in self.windows()]
                    if titles and (want is None or want & set(titles)):
                        time.sleep(1.0)  # let the window finish populating
                        self.activate()
                        return
                except (LookupError, AXError):
                    pass
            time.sleep(0.3)
        raise TimeoutError(f"{self.bundle_id}: no window {want or ''!r} after {timeout}s")

    def quit(self, force: bool = False, timeout: float = 10.0) -> None:
        app = self._running()
        if app is None:
            return
        app.forceTerminate() if force else app.terminate()
        deadline = time.time() + timeout
        while self.is_running() and time.time() < deadline:
            time.sleep(0.2)
        if self.is_running():
            raise TimeoutError(f"{self.bundle_id} did not quit (unsaved changes? use force=True)")

    def activate(self) -> None:
        """Bring the app to the front (AppleScript `activate`; activateWithOptions_ is ignored from
        a background process on recent macOS, OS_DIFFERENCES §3)."""
        if not self.is_running():
            raise LookupError(f"{self.bundle_id} is not running")
        for attempt in range(50):  # up to 10 s
            if self.is_frontmost():
                return
            if attempt % 10 == 0:
                subprocess.run(["osascript", "-e", f'tell application id "{self.bundle_id}" to activate'],
                               check=True, capture_output=True)
            time.sleep(0.2)
        raise RuntimeError(f"could not bring {self.bundle_id} to the front")

    def is_frontmost(self) -> bool:
        """Owner of the frontmost on-screen window. (NSWorkspace.frontmostApplication is cached and
        goes stale in a process without a run loop.)"""
        for w in Quartz.CGWindowListCopyWindowInfo(
                Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID):
            if w["kCGWindowLayer"] == 0:
                return w["kCGWindowOwnerPID"] == self.pid
        return False

    def windows(self) -> list[Element]:
        return [Element(w) for w in (self.element().attr("AXWindows") or [])]

    def focused_window(self) -> Element | None:
        w = self.element().attr("AXFocusedWindow")
        return Element(w) if w is not None else None

    def menubar(self) -> Element | None:
        m = self.element().attr("AXMenuBar")
        return Element(m) if m is not None else None

    def wait(self, seconds: float) -> None:
        time.sleep(seconds)
