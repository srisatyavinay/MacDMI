"""Thin wrapper over macOS AXUIElement (replaces pywinauto's UIAWrapper)."""
from __future__ import annotations

from AppKit import NSRunningApplication
from ApplicationServices import (
    AXIsProcessTrusted,
    AXUIElementCopyActionNames,
    AXUIElementCopyAttributeNames,
    AXUIElementCopyAttributeValue,
    AXUIElementCopyParameterizedAttributeNames,
    AXUIElementCreateApplication,
    AXUIElementIsAttributeSettable,
    kAXErrorAttributeUnsupported,
    kAXErrorNoValue,
    kAXErrorSuccess,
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


class Element:
    __slots__ = ("ref",)

    def __init__(self, ref):
        self.ref = ref

    @classmethod
    def application(cls, bundle_id: str) -> "Element":
        apps = NSRunningApplication.runningApplicationsWithBundleIdentifier_(bundle_id)
        if len(apps) != 1:
            raise LookupError(f"expected 1 running instance of {bundle_id}, found {len(apps)}")
        return cls(AXUIElementCreateApplication(apps[0].processIdentifier()))

    def __eq__(self, other) -> bool:
        return isinstance(other, Element) and CFEqual(self.ref, other.ref)

    def __hash__(self) -> int:
        return CFHash(self.ref)

    def attr(self, name: str):
        """Attribute value, or None when the element does not have it."""
        err, value = AXUIElementCopyAttributeValue(self.ref, name, None)
        if err == kAXErrorSuccess:
            return value
        if err in _ABSENT:
            return None
        raise AXError(err, name)

    def attr_names(self) -> list[str]:
        return list(self._names(AXUIElementCopyAttributeNames, "attribute names"))

    def param_attr_names(self) -> list[str]:
        return list(self._names(AXUIElementCopyParameterizedAttributeNames, "parameterized names"))

    def actions(self) -> list[str]:
        return list(self._names(AXUIElementCopyActionNames, "action names"))

    def is_settable(self, name: str) -> bool:
        err, settable = AXUIElementIsAttributeSettable(self.ref, name, None)
        if err == kAXErrorSuccess:
            return bool(settable)
        if err in _ABSENT:
            return False
        raise AXError(err, f"settable {name}")

    def children(self) -> list["Element"]:
        return [Element(c) for c in (self.attr("AXChildren") or [])]

    def _names(self, fn, what):
        err, names = fn(self.ref, None)
        if err != kAXErrorSuccess:
            raise AXError(err, what)
        return names or []
