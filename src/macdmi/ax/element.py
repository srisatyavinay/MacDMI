"""Thin wrapper over macOS AXUIElement (replaces pywinauto's UIAWrapper)."""
from __future__ import annotations

from AppKit import NSRunningApplication
from Foundation import NSDate, NSRunLoop
from ApplicationServices import (
    AXIsProcessTrusted,
    AXUIElementCopyActionNames,
    AXUIElementCopyAttributeNames,
    AXUIElementCopyAttributeValue,
    AXUIElementCopyParameterizedAttributeNames,
    AXUIElementCopyParameterizedAttributeValue,
    AXUIElementCreateApplication,
    AXUIElementGetPid,
    AXUIElementIsAttributeSettable,
    AXUIElementPerformAction,
    AXUIElementSetAttributeValue,
    AXValueGetValue,
    kAXErrorAttributeUnsupported,
    kAXErrorFailure,
    kAXErrorNoValue,
    kAXErrorSuccess,
    kAXValueCGPointType,
    kAXValueCGSizeType,
)
from CoreFoundation import CFEqual, CFHash

# Errors meaning "this element has no such attribute/value" rather than a failure.
_ABSENT = {kAXErrorAttributeUnsupported, kAXErrorNoValue}


class AXError(RuntimeError):
    def __init__(self, code: int, what: str):
        super().__init__(f"AX error {code} on {what}")
        self.code = code


def require_trusted() -> None:
    if not AXIsProcessTrusted():
        raise PermissionError(
            "This process lacks Accessibility permission "
            "(System Settings → Privacy & Security → Accessibility)."
        )


def _record(err: int, what: str, errors: dict | None) -> None:
    """kAXErrorFailure on a read is recorded in ``errors`` when the caller passes one; every
    other error (and kAXErrorFailure without ``errors``) raises. See docs/OS_DIFFERENCES.md §1."""
    if err == kAXErrorFailure and errors is not None:
        errors[what] = err
        return
    raise AXError(err, what)


def running(bundle_id: str) -> list:
    """Running instances of an app. NSRunningApplication's list is updated by run-loop notifications, and
    this harness never runs the loop, so after many quit/relaunch cycles it went stale (a relaunched Pages
    was reported as not running, 2026-12-03); pumping the loop briefly first refreshes it."""
    NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.05))
    return list(NSRunningApplication.runningApplicationsWithBundleIdentifier_(bundle_id))


class Element:
    __slots__ = ("ref",)

    def __init__(self, ref):
        self.ref = ref

    @classmethod
    def application(cls, bundle_id: str) -> "Element":
        apps = running(bundle_id)
        if len(apps) != 1:
            raise LookupError(f"expected 1 running instance of {bundle_id}, found {len(apps)}")
        return cls(AXUIElementCreateApplication(apps[0].processIdentifier()))

    def __eq__(self, other) -> bool:
        return isinstance(other, Element) and CFEqual(self.ref, other.ref)

    def __hash__(self) -> int:
        return CFHash(self.ref)

    # ---- reads -------------------------------------------------------------
    def attr(self, name: str, errors: dict | None = None):
        """Attribute value, or None when the element does not have it."""
        err, value = AXUIElementCopyAttributeValue(self.ref, name, None)
        if err == kAXErrorSuccess:
            return value
        if err not in _ABSENT:
            _record(err, name, errors)
        return None

    def param_attr(self, name: str, param):
        err, value = AXUIElementCopyParameterizedAttributeValue(self.ref, name, param, None)
        if err == kAXErrorSuccess:
            return value
        if err in _ABSENT:
            return None
        raise AXError(err, f"{name}({param!r})")

    def attr_names(self) -> list[str]:
        return list(self._names(AXUIElementCopyAttributeNames, "attribute names"))

    def param_attr_names(self) -> list[str]:
        return list(self._names(AXUIElementCopyParameterizedAttributeNames, "parameterized names"))

    def actions(self, errors: dict | None = None) -> list[str]:
        return list(self._names(AXUIElementCopyActionNames, "action names", errors))

    def is_settable(self, name: str) -> bool:
        err, settable = AXUIElementIsAttributeSettable(self.ref, name, None)
        if err == kAXErrorSuccess:
            return bool(settable)
        if err in _ABSENT:
            return False
        raise AXError(err, f"settable {name}")

    def children(self, errors: dict | None = None) -> list["Element"]:
        return [Element(c) for c in (self.attr("AXChildren", errors) or [])]

    def frame(self) -> tuple[float, float, float, float] | None:
        """(x, y, width, height) in screen points (top-left origin), or None if not exposed."""
        pos, size = self.attr("AXPosition"), self.attr("AXSize")
        if pos is None or size is None:
            return None
        _, p = AXValueGetValue(pos, kAXValueCGPointType, None)
        _, s = AXValueGetValue(size, kAXValueCGSizeType, None)
        return (p.x, p.y, s.width, s.height)

    def pid(self) -> int:
        err, pid = AXUIElementGetPid(self.ref, None)
        if err != kAXErrorSuccess:
            raise AXError(err, "pid")
        return pid

    # ---- writes ------------------------------------------------------------
    def perform(self, action: str = "AXPress") -> None:
        err = AXUIElementPerformAction(self.ref, action)
        if err != kAXErrorSuccess:
            raise AXError(err, action)

    def set_attr(self, name: str, value) -> None:
        err = AXUIElementSetAttributeValue(self.ref, name, value)
        if err != kAXErrorSuccess:
            raise AXError(err, f"set {name}")

    def _names(self, fn, what, errors=None):
        err, names = fn(self.ref, None)
        if err == kAXErrorSuccess:
            return names or []
        _record(err, what, errors)
        return []
