"""Deterministic path execution with verification (proposal section 4.3)."""
from __future__ import annotations

import time

from .extract import MENU_ROLES, Snapshot, snapshot
from .safety import is_destructive


class DMIError(Exception):
    """Structured failure reported back to the LLM (and counted for RQ3)."""

    def __init__(self, code, message="", step=None, expected=None, observed=None, hint=None):
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.step = code, message, step
        self.expected, self.observed, self.hint = expected, observed, hint

    def to_dict(self) -> dict:
        return {k: v for k, v in {
            "code": self.code, "message": self.message, "step": self.step,
            "expected": self.expected, "observed": self.observed, "hint": self.hint,
        }.items() if v is not None}


class Resolver:
    def __init__(self, app, forest: dict, graph: dict | None = None, timeout: float = 3.0,
                 allow_destructive: bool = False):
        self.app, self.forest, self.graph = app, forest, graph or {"nodes": {}}
        self.timeout, self.allow_destructive = timeout, allow_destructive

    # ---- helpers ---------------------------------------------------------
    def snap(self) -> Snapshot:
        return snapshot(self.app)

    def poll(self, cid, timeout=None) -> tuple[Snapshot, object]:
        """Re-find a control by stable id in a *fresh* snapshot (never cached handles)."""
        end = time.time() + (timeout if timeout is not None else self.timeout)
        while True:
            s = self.snap()
            if cid in s:
                return s, s.controls[cid]
            if time.time() >= end:
                return s, None
            self.app.wait(0.15)

    def label(self, cid) -> str:
        n = self.graph["nodes"].get(cid)
        return n["label"] if n else cid

    def press_checked(self, snap: Snapshot, cid: str, step=None):
        c = snap.controls[cid]
        if not c.enabled:
            raise DMIError("NOT_ENABLED", f"{c.label!r} is disabled", step=step, hint="a precondition (selection, open document) may be missing")
        if is_destructive(c.label, c.role) and not self.allow_destructive:
            raise DMIError("DESTRUCTIVE_BLOCKED", f"{c.label!r} is blocked by the safety policy", step=step)
        if not snap.nodes[cid].press():
            raise DMIError("VERIFY_FAILED", f"AXPress on {c.label!r} was rejected", step=step, observed=c.actions)

    # ---- reach -----------------------------------------------------------
    def reach(self, cid: str) -> Snapshot:
        """Make `cid` reachable (open menus / dialogs / tabs) and return a fresh snapshot."""
        snap = self.snap()
        c = snap.controls.get(cid)
        if c is not None and c.kind != "menu":
            return snap  # already on screen: nothing to navigate
        if cid not in self.forest["path"]:
            raise DMIError("NOT_FOUND", f"unknown control id {cid}", hint="call get_model/get_tree for valid ids")
        path = self.forest["path"][cid]
        if any(x.selected for x in snap.controls.values() if x.role in MENU_ROLES):
            self.app.press_keys("escape")  # start from a closed menu bar
            self.app.wait(0.2)
        for i, step in enumerate(path):
            s, sc = self.poll(step)
            if sc is None:
                raise DMIError("NOT_FOUND", f"path step {i} ({self.label(step)}) is not on screen",
                               step=i, expected=self.label(step), observed=f"{len(s.controls)} controls visible")
            if sc.selected and sc.role in MENU_ROLES:
                continue  # already open
            self.press_checked(s, step, step=i)
            self.app.wait(0.25)
        s, sc = self.poll(cid)
        if sc is None:
            raise DMIError("TIMEOUT", f"{self.label(cid)} did not appear after navigating {len(path)} step(s)",
                           step=len(path), expected=self.label(cid))
        return s

    # ---- fresh reads --------------------------------------------------------
    def close_menus(self, levels: int):
        for _ in range(levels):
            self.app.press_keys("escape")
            self.app.wait(0.15)

    def read_fresh(self, cid: str):
        """Current state of a control. macOS only refreshes a menu item's check mark / enabled state
        while its menu is open, so menu targets are re-reached (menus opened) before reading, then closed."""
        snap = self.reach(cid)
        c = snap.controls[cid]
        if c.kind == "menu":
            self.close_menus(len(self.forest["path"].get(cid, [])))
        return c
