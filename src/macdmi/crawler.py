"""Offline crawler: builds the UI Navigation Graph (proposal section 4.2).

1. Read the whole menu tree without pressing anything (menus are enumerable).
2. For each non-destructive menu item that opens a window ("..." convention),
   open it, record what appears, explore its tabs one level deep, then close it.
Destructive items are recorded as skipped so coverage is reported honestly.

    python -m macdmi.crawler --app com.apple.TextEdit --out models/textedit
"""
from __future__ import annotations

import argparse
import time

from . import graph as G
from .extract import MENU_ROLES, Snapshot, snapshot
from .resolver import DMIError, Resolver
from .safety import excluded_path, is_destructive

OPENER_SUFFIXES = ("…", "...")
TAB_ROLES = {"RadioButton", "Tab"}


def _edge_kind(parent_role: str) -> str:
    return "reveal" if parent_role in MENU_ROLES else "contains"


def _add(graph, snap: Snapshot, only=None, reveal_only=False):
    """reveal_only: `only` was revealed by an action, so drop structural edges from outside it
    (they would give a shorter but wrong path that skips the revealing action)."""
    for cid, c in snap.controls.items():
        if only is not None and cid not in only:
            continue
        graph["nodes"].setdefault(cid, c.to_json())
        if c.parent_id and not (reveal_only and only is not None and c.parent_id not in only):
            graph["edges"].append({"src": c.parent_id, "dst": cid, "kind": _edge_kind(snap.controls[c.parent_id].role)})


def _close_extra_windows(app, baseline_windows: int) -> bool:
    for _ in range(3):
        n = sum(1 for r in app.roots() if r.role != "MenuBar")
        if n <= baseline_windows:
            return True
        app.press_keys("escape")
        app.wait(0.4)
    return sum(1 for r in app.roots() if r.role != "MenuBar") <= baseline_windows


def crawl(app, max_dialogs: int = 20, time_budget: float = 300.0, log=print, openers: list[str] | None = None) -> dict:
    t0 = time.time()
    app.launch()
    base = snapshot(app)
    graph = {"nodes": {}, "edges": [], "meta": {"app": app.bundle_id, "skipped": [], "errors": []}}
    _add(graph, base)
    baseline_windows = sum(1 for r in app.roots() if r.role != "MenuBar")
    base_ids = set(base.controls)

    for c in base.controls.values():
        if c.kind == "menu" and c.role == "MenuItem" and is_destructive(c.label, c.role):
            graph["meta"]["skipped"].append({"id": c.id, "label": c.label, "reason": "destructive"})

    if openers:  # explicit allowlist of menu item labels that open windows (e.g. "Show Fonts")
        cands = [c for c in base.controls.values() if c.kind == "menu" and c.role == "MenuItem"
                 and c.label in openers and c.enabled and not is_destructive(c.label, c.role)]
    else:  # heuristic: macOS convention is that "..." items open a window or sheet
        cands = [c for c in base.controls.values()
                 if c.kind == "menu" and c.role == "MenuItem" and c.label.endswith(OPENER_SUFFIXES)
                 and c.enabled and not is_destructive(c.label, c.role) and not excluded_path(c.path_hint)]
    openers = cands[:max_dialogs]

    for op in openers:
        if time.time() - t0 > time_budget:
            graph["meta"]["errors"].append("time budget exhausted")
            break
        try:
            _explore_opener(app, graph, op, baseline_windows, base_ids, log)
        except DMIError as e:
            graph["meta"]["errors"].append({"opener": op.label, **e.to_dict()})
            log(f"  ! {op.label}: {e.code} {e.message}")
        if not _close_extra_windows(app, baseline_windows):
            log("  reset: relaunching app")
            app.relaunch()
            baseline_windows = sum(1 for r in app.roots() if r.role != "MenuBar")

    forest = G.build_forest(graph)
    graph["meta"].update({
        "seconds": round(time.time() - t0, 1), "nodes": len(graph["nodes"]),
        "menu_items": sum(1 for n in graph["nodes"].values() if n["kind"] == "menu"),
        "window_controls": sum(1 for n in graph["nodes"].values() if n["kind"] != "menu"),
        "dialogs_explored": len(openers), "forest_errors": G.validate(graph, forest),
    })
    return graph


def _explore_opener(app, graph, op, baseline_windows, base_ids, log):
    forest = G.build_forest(graph)
    r = Resolver(app, forest, graph)
    snap = r.reach(op.id)
    before = set(snap.controls)
    r.press_checked(snap, op.id)
    app.wait(0.8)
    opened = snapshot(app)
    new = {cid for cid in opened.controls if cid not in before}
    log(f"  {op.label}: +{len(new)} controls")
    _add(graph, opened, only=new, reveal_only=True)
    for cid in new:
        p = opened.controls[cid].parent_id
        if p is None or p not in new:
            graph["edges"].append({"src": op.id, "dst": cid, "kind": "reveal"})
    # one level of tab exploration inside the new window
    tabs = [opened.controls[c] for c in new if opened.controls[c].role in TAB_ROLES and opened.controls[c].in_tabs
            and not is_destructive(opened.controls[c].label, opened.controls[c].role) and opened.controls[c].enabled]
    for tab in tabs:
        s = snapshot(app)
        if tab.id not in s:
            continue
        if not s.nodes[tab.id].press():
            continue
        app.wait(0.5)
        after = snapshot(app)
        fresh = {cid for cid in after.controls if cid not in s.controls and cid not in graph["nodes"]}
        _add(graph, after, only=fresh, reveal_only=True)
        for cid in fresh:
            p = after.controls[cid].parent_id
            if p is None or p not in fresh:
                graph["edges"].append({"src": tab.id, "dst": cid, "kind": "reveal"})
        log(f"    tab {tab.label}: +{len(fresh)} controls")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True, help="bundle id, e.g. com.apple.TextEdit")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-dialogs", type=int, default=20)
    ap.add_argument("--openers", default="", help="comma-separated menu item labels to open, e.g. 'Settings…,Show Fonts'")
    ap.add_argument("--keys", default="", help="key spec pressed after launch, e.g. cmd+n to open a document")
    a = ap.parse_args()
    from .ax import MacApp, trusted
    if not trusted():
        raise SystemExit("Grant Accessibility permission to this terminal (System Settings > Privacy & Security > Accessibility).")
    app = MacApp(a.app)
    app.launch()
    if a.keys:
        app.press_keys(a.keys)
        app.wait(0.8)
    g = crawl(app, max_dialogs=a.max_dialogs, openers=[x.strip() for x in a.openers.split(',') if x.strip()] or None)
    f = G.build_forest(g)
    G.save(a.out, g, f)
    print({k: v for k, v in g["meta"].items() if k != "skipped"}, "skipped:", len(g["meta"]["skipped"]))


if __name__ == "__main__":
    main()
