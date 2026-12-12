"""UI Navigation Graph construction by DFS differential capture (paper §4.1).

Per context (a selection state such as "text selected" or "table selected"):
  1. read every control; menus are read structurally (closed menus are enumerable on macOS, so the
     menu tree needs no clicks); window controls on the initial screen hang off the virtual root;
  2. DFS: activate a candidate, capture again, and add an edge candidate -> every newly revealed
     control; recurse into revealed candidates up to `max_depth`;
  3. restore the prior state: Escape, then Cancel/Close/Done buttons or a window's close button,
     then pressing a toggle again, then re-applying the context's setup steps (e.g. re-selecting the
     text, which Escape or a menu command deselects), then Cmd+Z for a probe that edited the
     document, then a full fixture reset (counted; paper: restart the app).
Each control is probed once per context (DFS visited set), even if several probes reveal it.
Controls matching the manual blocklist are never activated and are left out of the graph.
"""
from __future__ import annotations

import re
import time
from collections import Counter
from dataclasses import dataclass, field

from ..ax import input as inp
from ..ax.snapshot import Control, snapshot
from .forest import ROOT

CLICK_ROLES = {"AXButton", "AXMenuButton", "AXPopUpButton", "AXRadioButton", "AXCheckBox",
               "AXDisclosureTriangle", "AXTab"}
OPENER_SUFFIXES = ("…", "...")
CLOSE_NAMES = ("Cancel", "Close", "Done", "OK")


@dataclass
class CrawlConfig:
    blocklist: list[str]                 # regexes, matched case-insensitively against the whole name
    excluded_submenus: list[str]         # submenus not explored (dynamic lists, leave the app)
    openers: list[str] = field(default_factory=list)  # extra menu items that open windows
    leaf_windows: list[str] = field(default_factory=list)  # window-title regexes: controls recorded, not probed
    galleries: list[str] = field(default_factory=list)  # toolbar buttons whose revealed thumbnails are not probed
    inserters: list[str] = field(default_factory=list)  # toolbar buttons that insert an object: what they reveal is not recorded
    max_depth: int = 3
    settle: float = 0.8
    budget_s: float | None = None        # per context; None = explore until no candidate is left

    def __post_init__(self):
        self._rx = [re.compile(p, re.I) for p in self.blocklist]
        self._leaf = [re.compile(p, re.I) for p in self.leaf_windows]

    def leaf_window(self, title: str | None) -> bool:
        return any(rx.fullmatch(title or "") for rx in self._leaf)

    def blocked(self, c: Control) -> bool:
        if c.name in self.excluded_submenus or any(n in self.excluded_submenus for n in c.path_names):
            return True
        return self.blocked_name(c.name)

    def blocked_name(self, name: str) -> bool:
        return any(rx.fullmatch(name or "") for rx in self._rx)


class Crawler:
    def __init__(self, app, cfg: CrawlConfig, reset, log=print, reselect=None):
        """`reset()` restores the context's initial state from scratch (fixture + setup steps);
        `reselect()` re-applies only the setup steps to the open document."""
        self.app, self.cfg, self.reset, self.log, self.reselect = app, cfg, reset, log, reselect
        self.ung = {"nodes": {ROOT: {"name": "Root", "control_type": "Root", "description": ""}}, "edges": {ROOT: []}}
        self.observed: dict[str, dict] = {}   # every control seen, blocked or not (coverage denominator)
        self.blocked: dict[str, dict] = {}
        self.meta: dict = {"contexts": []}

    # ---- graph -------------------------------------------------------------------------------
    def _node(self, c: Control) -> None:
        self.observed.setdefault(c.uid, c.node())
        self.ung["nodes"].setdefault(c.uid, c.node())
        self.ung["edges"].setdefault(c.uid, [])

    def _edge(self, src: str, dst: str, stats: dict) -> None:
        if src != dst and dst not in self.ung["edges"][src]:
            self.ung["edges"][src].append(dst)
            stats["edges"] += 1

    def _admit(self, c: Control) -> bool:
        self.observed.setdefault(c.uid, c.node())
        if self.cfg.blocked(c):
            self.blocked.setdefault(c.uid, {"name": c.name, "role": c.role, "path": c.path_names})
            return False
        self._node(c)
        return True

    # ---- state -------------------------------------------------------------------------------
    def _snap(self, closed_menus=False):
        return snapshot(self.app.element(), closed_menus=closed_menus)

    def signature(self, controls=None):
        cs = controls if controls is not None else self._snap()
        overlay = any(c.surface in ("menu", "popover", "sheet") for c in cs)
        windows = len(self.app.windows())
        return frozenset(c.uid for c in cs if c.surface == "window" and c.focused_window), overlay, windows

    def restore(self, base, undo: list[str | None], stats: dict, pressed: Control | None = None) -> str:
        """Return to the context baseline; returns how ('none', 'escape', 'close', 'undo', 'reselect', 'cmdz', 'reset').
        `undo` holds, per activated control (in order), the uid to press to revert it, or None."""
        how, escapes = "none", 0
        for _ in range(5):
            sig = self.signature()
            if sig == base:
                return how
            if sig[1] and escapes < 2:
                inp.press_keys(self.app.pid, "escape")
                stats["restore_escape"] += 1
                how, escapes = "escape", escapes + 1
                time.sleep(0.4)
                continue
            if (sig[1] or sig[2] > base[2]) and self._close_extra():
                stats["restore_close"] += 1
                how = "close"
                time.sleep(0.6)
                continue
            break
        if self.signature() == base:
            return how
        known = [u for u in undo if u is not None]
        if known:  # revert what can be reverted (e.g. the prefix's tab); a plain button often changed nothing
            for uid in reversed(known):
                c = self._find(uid)
                if c is None:
                    break
                _press(c)
                time.sleep(self.cfg.settle)
            stats["restore_undo"] += 1
            if self.signature() == base:
                return "undo"
        if self.reselect is not None and not self.signature()[1]:
            self.reselect()
            stats["restore_reselect"] += 1
            if self.signature() == base:
                return "reselect"
            for _ in range(4):  # the probe edited the document (a style "Update"; inserting then changing a table)
                inp.press_keys(self.app.pid, "cmd+z")
                time.sleep(self.cfg.settle)
                self.reselect()
                stats["restore_cmdz"] += 1
                if self.signature() == base:
                    return "cmdz"
        sig = self.signature()
        stats["reset_reasons"].append({"after": pressed.name if pressed else None,
                                       "missing": sorted(base[0] - sig[0])[:5], "extra": sorted(sig[0] - base[0])[:5],
                                       "overlay": sig[1], "windows": [base[2], sig[2]]})
        stats["restore_reset"] += 1
        self.reset()
        if self.signature() != base:
            stats["errors"].append("state after reset differs from the context baseline")
        return "reset"

    def _close_extra(self) -> bool:
        """Dismiss a sheet, else one window that is not the document, by its Cancel/Close/Done/OK
        button, else the window's close button. The document window (AXMain) is never closed: while
        a floating panel such as Colors is open the document stays the focused window."""
        cs = [c for c in self._snap() if c.role == "AXButton" and c.name in CLOSE_NAMES]
        targets = [[c for c in cs if c.surface == "sheet"]]
        extra = [w for w in self.app.windows() if not w.attr("AXMain", {})]
        if extra:
            targets.append([c for c in cs if c.surface_id == hash(extra[0])])
        for group in targets:
            for name in CLOSE_NAMES:
                c = next((c for c in group if c.name == name), None)
                if c is not None:
                    _press(c)
                    return True
        if extra:
            close = extra[0].attr("AXCloseButton", {})
            if close is not None:
                type(extra[0])(close).perform("AXPress")
                return True
        return False

    def _find(self, uid: str) -> Control | None:
        return next((c for c in self._snap() if c.uid == uid), None)

    def _press_path(self, path: list[str], undo: list, stats: dict) -> bool:
        for uid in path:
            c = self._find(uid)
            if c is None:
                stats["errors"].append(f"replay: {self.ung['nodes'].get(uid, {}).get('name', uid)!r} not on screen")
                return False
            self._activate(c, undo)
        return True

    def _activate(self, c: Control, undo: list) -> None:
        """Press `c` and push how to revert it: a radio button (a tab) by re-selecting the sibling that
        was selected before; a checkbox or disclosure triangle by pressing it again; else unknown."""
        if c.role == "AXRadioButton":  # siblings by the real parent: two tab bars can share an id path
            group = _parent(c)
            prev = next((x.uid for x in self._snap() if x.role == "AXRadioButton" and x.uid != c.uid
                         and x.value in (1, True, 1.0) and _parent(x) == group), None)
            undo.append(prev)
        elif c.role in ("AXCheckBox", "AXDisclosureTriangle"):
            undo.append(c.uid)
        elif c.surface in ("menubar", "menu") or c.role in ("AXPopUpButton", "AXMenuButton"):
            pass  # opens an overlay; Escape reverts it
        else:
            undo.append(None)
        _press(c)
        time.sleep(self.cfg.settle)

    # ---- exploration ---------------------------------------------------------------------------
    def crawl_context(self, name: str, done: Counter | None = None) -> dict:
        """`done` (resume): (name, role) of top-level candidates an earlier run already probed; each
        is skipped once. Their nodes and edges must already be in self.ung (see build --resume)."""
        stats = {"name": name, "probes": 0, "skipped_done": 0, "reveals": 0, "edges": 0, "restore_escape": 0, "restore_close": 0,
                 "restore_undo": 0, "restore_reselect": 0, "restore_cmdz": 0, "restore_reset": 0, "candidates": 0, "unexplored": 0, "errors": [],
                 "reset_reasons": [], "probe_log": []}
        self.meta["contexts"].append(stats)  # kept (with "fatal") if the context dies
        self._probed: set[str] = set()
        t0 = time.time()
        self.reset()
        full = self._snap(closed_menus=True)
        menu_path: dict[str, list[str]] = {}
        for c in full:
            if not self._admit(c):
                continue
            if c.surface in ("menubar", "menu"):
                parent = c.parent_uid if c.parent_uid in self.ung["nodes"] else ROOT
                self._edge(parent, c.uid, stats)
                menu_path[c.uid] = (menu_path.get(c.parent_uid, []) + [c.parent_uid]) if c.parent_uid else []
            elif c.surface == "window" and c.focused_window:
                self._edge(ROOT, c.uid, stats)
        base = self.signature()
        stats["baseline"] = sorted(base[0])  # window controls on the context's start screen (context tags)
        cands = [(menu_path.get(c.uid, []), c) for c in full if c.uid in self.ung["nodes"] and self._candidate(c)]
        stats["candidates"] = len(cands)
        deadline = t0 + self.cfg.budget_s if self.cfg.budget_s else float("inf")
        for i, (prefix, c) in enumerate(cands):
            if done and done[(c.name, c.role)] > 0:
                done[(c.name, c.role)] -= 1
                stats["skipped_done"] += 1
                self._probed.add(c.uid)
                continue
            if time.time() > deadline:
                stats["unexplored"] = len(cands) - i
                stats["errors"].append("time budget exhausted")
                break
            try:
                self._probe(prefix, c, 1, base, stats, deadline)
            except Exception as e:  # AX errors, vanished elements: recorded, then a full reset
                stats["errors"].append(f"probe {c.name!r}: {type(e).__name__}: {e}")
                stats["restore_reset"] += 1
                self.reset()
        stats["seconds"] = round(time.time() - t0, 1)
        self.log(f"  context {name}: {stats['probes']} probes, {stats['reveals']} reveals, "
                 f"{stats['restore_reset']} resets, {len(stats['errors'])} errors, {stats['seconds']}s")
        return stats

    def _candidate(self, c: Control) -> bool:
        if not c.enabled:
            return False
        if c.surface in ("menubar", "menu"):
            return c.role == "AXMenuItem" and (c.name.endswith(OPENER_SUFFIXES) or c.name in self.cfg.openers)
        return c.surface == "window" and c.role in CLICK_ROLES

    def _probe(self, prefix: list[str], c: Control, depth: int, base, stats: dict, deadline: float) -> None:
        if c.uid in self._probed:
            return
        self._probed.add(c.uid)
        stats["probes"] += 1
        undo: list = []
        if not self._press_path(prefix, undo, stats):
            self.restore(base, undo, stats)
            return
        live = self._find(c.uid)
        if live is None or not live.enabled:
            self.restore(base, undo, stats)
            return
        before = {x.uid for x in self._snap(closed_menus=True)}
        self._activate(live, undo)
        after = self._snap(closed_menus=True)
        new = [x for x in after if x.uid not in before]
        leaf_sids = {hash(w) for w in self.app.windows() if self.cfg.leaf_window(w.attr("AXTitle", {}))}
        gallery = c.control_type == "Button" and c.name in self.cfg.galleries
        if c.control_type == "Button" and c.name in self.cfg.inserters:
            new = []
        children = []
        if new:
            stats["reveals"] += 1
            new_uids = {x.uid for x in new}
            for x in new:
                if not self._admit(x):
                    continue
                # inside a revealed menu the structure is the menu tree; anything else is shown
                # by activating c alone
                parent = x.parent_uid if (x.surface == "menu" and x.parent_uid in new_uids
                                          and x.parent_uid in self.ung["nodes"]) else c.uid
                self._edge(parent, x.uid, stats)
                if (depth < self.cfg.max_depth and x.surface != "menu" and x.role in CLICK_ROLES and x.enabled
                        and x.surface_id not in leaf_sids and not gallery):
                    children.append(x)
        how = self.restore(base, undo, stats, live)
        stats["probe_log"].append({"name": c.name, "role": c.role, "uid": c.uid, "depth": depth, "revealed": len(new),
                                   "restore": how})
        self.log(f"    {time.strftime('%H:%M:%S')} probe {stats['probes']} d{depth} {c.name or c.role!r}: "
                 f"{len(new)} new, restore={how}")
        for x in children:
            if time.time() > deadline:
                return
            self._probe(prefix + [c.uid], x, depth + 1, base, stats, deadline)


def _parent(c: Control):
    p = c.el.attr("AXParent", {})
    return type(c.el)(p) if p is not None else None


def _press(c: Control) -> None:
    c.el.perform("AXPress" if "AXPress" in c.actions or not c.actions else c.actions[0])


def reachable(ung: dict) -> dict:
    """Drop nodes not reachable from the root (the forest builder requires a connected UNG)."""
    seen, stack = {ROOT}, [ROOT]
    while stack:
        for c in ung["edges"].get(stack.pop(), []):
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return {"nodes": {u: n for u, n in ung["nodes"].items() if u in seen},
            "edges": {u: [c for c in e if c in seen] for u, e in ung["edges"].items() if u in seen}}
