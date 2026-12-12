"""The `visit` executor (paper §3.4, §4.3): from a declared target id to a performed interaction.

Per command: resolve the unique click path in the forest (commands.py), find the deepest path step
visible on the topmost operable surface by reverse search (closing surfaces that contain none of
it, priority OK > Done > Close > Cancel), then walk forward, waiting for each step with retries and
a fuzzy matcher (control type, name similarity, ancestor overlap), and finally click or enter text.
Failures are structured (code, message, step) and stop the call: later commands may depend on
earlier ones. Shortcut keys are sent once, never retried.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

from ..ax import input as inp
from ..ax.element import AXError
from ..ax.snapshot import EDIT_ROLES, Control, snapshot, topmost
from .commands import Command, CommandError, FurtherQuery, filter_leaf_targets, parse_visit, resolve_path

PRESS_ACTIONS = ("AXPress", "AXPick", "AXConfirm", "AXShowMenu")
CLOSE_ORDER = ("OK", "Done", "Close", "Cancel")


class VisitError(Exception):
    def __init__(self, code: str, message: str, step: int | None = None):
        super().__init__(f"{code}: {message}")
        self.code, self.message, self.step = code, message, step


@dataclass
class Topology:
    """A published topology (model/build.py output) plus the app's blocklist."""
    dir: Path
    forest: dict
    id_map: dict
    entry_refs: dict
    core_text: str
    blocklist: list = field(default_factory=list)
    contexts: dict = field(default_factory=dict)  # context name -> description (contexts.json)

    @classmethod
    def load(cls, d: str | Path, blocklist: list | None = None) -> "Topology":
        d = Path(d)
        read = lambda n: json.loads((d / f"{n}.json").read_text())
        ctx = {c["name"]: c["description"] for c in read("contexts")} if (d / "contexts.json").exists() else {}
        return cls(d, read("forest"), read("id_map"), read("entry_refs"), (d / "core.txt").read_text(),
                   blocklist or [], ctx)

    def full_path(self, unique_id: str) -> list[str]:
        """Root-to-node click path. A node in a shared subtree is entered through a reference stub
        (the lowest-numbered one), as `visit` does with entry_ref_id."""
        nodes = self.forest["nodes"]
        defines = {n["defines"]: u for u, n in nodes.items() if n.get("subtree_root")}
        refs: dict[str, str] = {}
        for u in sorted((u for u, n in nodes.items() if n.get("is_ref")), key=lambda u: self.id_map[u]):
            refs.setdefault(defines[nodes[u]["ref_to"]], u)
        path, root = list(nodes[unique_id]["navigation_path"]), nodes[unique_id]["tree_root_id"]
        while nodes[root].get("subtree_root"):
            ref = refs[root]
            path, root = list(nodes[ref]["navigation_path"]) + path, nodes[ref]["tree_root_id"]
        return path

    def hint(self, unique_id: str) -> str:
        """Where a control is on screen, for NOT_FOUND / NOT_ENABLED messages ('' if anywhere)."""
        ctx = [self.contexts.get(c, c) for c in self.forest["nodes"][unique_id].get("contexts") or []]
        return f" This control appears when {' or '.join(ctx)}." if ctx else ""

    @property
    def reverse(self) -> dict:
        return {v: k for k, v in self.id_map.items()}

    def node(self, unique_id: str) -> dict:
        return self.forest["nodes"][unique_id]

    def blocked(self, name: str) -> bool:
        return any(re.fullmatch(p, name, re.I) for p in self.blocklist)


@dataclass
class Executor:
    app: object
    topo: Topology
    timeout: float = 3.0
    settle: float = 0.6
    fuzzy_threshold: float = 0.75

    # ---- entry point ------------------------------------------------------------------------
    def visit(self, raw) -> dict:
        """Run a visit call. Returns {"ok", "results": [...], "dropped": [...]}; a parse error or the
        first failing command stops the call."""
        t0 = time.time()
        try:
            parsed = parse_visit(raw)
            if isinstance(parsed, FurtherQuery):
                raise CommandError("further_query is a separate tool call")
            kept, dropped = filter_leaf_targets(parsed, self.topo.forest, self.topo.reverse)
        except (CommandError, KeyError, ValueError) as e:  # ValueError: malformed JSON
            return {"ok": False, "results": [], "dropped": [], "error": {"code": "PARSE_ERROR", "message": str(e)},
                    "seconds": round(time.time() - t0, 2)}
        results = []
        for i, cmd in enumerate(kept):
            r = self._run(i, cmd)
            results.append(r)
            if not r["ok"]:
                break
        return {"ok": all(r["ok"] for r in results) and len(results) == len(kept), "results": results,
                "dropped": [self._describe(c) for c in dropped], "seconds": round(time.time() - t0, 2)}

    def _describe(self, cmd: Command) -> dict:
        if cmd.kind == "shortcut":
            return {"shortcut_key": cmd.shortcut_key}
        uid = self.topo.reverse.get(cmd.id)
        return {"id": cmd.id, "name": self.topo.node(uid)["name"] if uid else None}

    def _run(self, index: int, cmd: Command) -> dict:
        t0 = time.time()
        rec = {"index": index, "kind": cmd.kind, **self._describe(cmd), "pressed": [], "fuzzy": 0, "retries": 0,
               "closed": 0}
        try:
            if cmd.kind == "shortcut":
                inp.press_keys(self.app.pid, cmd.shortcut_key)
            else:
                path = resolve_path(cmd, self.topo.forest, self.topo.reverse)
                rec["path"] = [self.topo.node(u)["name"] for u in path]
                self._navigate_and_act(path, cmd, rec)
            rec["ok"] = True
        except CommandError as e:
            rec.update(ok=False, error={"code": "PARSE_ERROR", "message": str(e)})
        except VisitError as e:
            hint = self.topo.hint(path[-1]) if e.code in ("NOT_FOUND", "NOT_ENABLED") else ""
            rec.update(ok=False, error={"code": e.code, "message": e.message + hint, "step": e.step})
        except AXError as e:
            rec.update(ok=False, error={"code": "AX_ERROR", "message": str(e)})
        rec["seconds"] = round(time.time() - t0, 2)
        return rec

    # ---- navigation --------------------------------------------------------------------------
    def reach(self, unique_id: str) -> dict:
        """Navigate to a forest node and confirm it is on screen, without activating it (RQ1 replay)."""
        t0 = time.time()
        path = self.topo.full_path(unique_id)
        rec = {"target": self.topo.node(unique_id)["name"], "path": [self.topo.node(u)["name"] for u in path],
               "pressed": [], "fuzzy": 0, "retries": 0, "closed": 0}
        try:
            self._navigate_and_act(path, Command("control", 0), rec, act=False)
            rec["ok"] = True
        except VisitError as e:
            rec.update(ok=False, error={"code": e.code, "message": e.message, "step": e.step})
        except AXError as e:
            rec.update(ok=False, error={"code": "AX_ERROR", "message": str(e)})
        rec["seconds"] = round(time.time() - t0, 2)
        return rec

    def _navigate_and_act(self, path: list[str], cmd: Command, rec: dict, act: bool = True) -> None:
        orig = [self.topo.node(u)["original_node_id"] for u in path]
        names = rec["path"]
        target_name = names[-1]
        if act and self.topo.blocked(target_name):
            raise VisitError("BLOCKED", f"{target_name!r} is on the safety blocklist", len(path) - 1)
        start = self._find_start(orig, rec)
        for j in range(start, len(orig)):
            c = self._wait_for(orig[j], rec, j)
            if j == len(orig) - 1 and not act:
                return
            if j < len(orig) - 1:
                self._press(c, j)
                rec["pressed"].append(c.name)
            elif cmd.kind == "edit":
                self._enter_text(c, cmd.text, j)
                rec["pressed"].append(c.name)
            else:
                self._press(c, j)
                rec["pressed"].append(c.name)
        time.sleep(self.settle)

    def _find_start(self, orig: list[str], rec: dict) -> int:
        """Reverse search on the topmost surface; close surfaces that hold none of the path."""
        for _ in range(5):
            top = topmost(snapshot(self.app.element()))
            uids = {c.uid for c in top}
            for i in range(len(orig) - 1, -1, -1):
                if orig[i] in uids or self._fuzzy(orig[i], top) is not None:
                    return i
            if not self._close_top(top):
                break
            rec["closed"] += 1
            time.sleep(0.5)
        raise VisitError("NOT_FOUND", f"no control on the path to {orig[-1].split('|', 1)[0]!r} is reachable "
                         "from the current screen", 0)

    def _close_top(self, top: list[Control]) -> bool:
        kinds = {c.surface for c in top} - {"menubar"}
        if kinds & {"menu", "popover"}:
            inp.press_keys(self.app.pid, "escape")
            return True
        for name in CLOSE_ORDER:
            for c in top:
                if c.name == name and c.role == "AXButton" and c.surface in ("sheet", "window"):
                    c.el.perform("AXPress")
                    return True
        w = self.app.focused_window()
        if w is not None and not w.attr("AXMain"):
            close = w.attr("AXCloseButton")
            if close is not None:
                type(w)(close).perform("AXPress")
                return True
        return False  # never close the document window

    def _wait_for(self, uid: str, rec: dict, step: int) -> Control:
        deadline = time.time() + self.timeout
        tries = 0
        while True:
            top = topmost(snapshot(self.app.element()))
            exact = next((c for c in top if c.uid == uid), None)
            if exact is not None:
                return exact
            fz = self._fuzzy(uid, top)
            if fz is not None:
                rec["fuzzy"] += 1
                return fz
            if time.time() > deadline:
                name = uid.split("|", 1)[0]
                raise VisitError("TIMEOUT" if step else "NOT_FOUND",
                                 f"expected control {name!r} did not appear after {tries} retries", step)
            tries += 1
            rec["retries"] += 1
            time.sleep(0.3)

    def _fuzzy(self, uid: str, controls: list[Control]) -> Control | None:
        """Best control of the same type whose *name* and ancestors are similar enough (paper §3.4:
        name variations). A stable AXIdentifier that differs means a different control: no match."""
        want = self._names.get(uid)
        if want is None or not want["name"]:
            return None
        primary, ctype, ancestors = uid.split("|", 2)
        want_ident = primary[1:-1] if primary.startswith("(") else ""
        want_anc = set(ancestors.split("/"))
        best, best_score = None, 0.0
        for c in controls:
            if c.control_type != ctype or not c.name:
                continue
            cp, _, canc = c.uid.split("|", 2)
            if want_ident and cp.startswith("(") and cp[1:-1] != want_ident:
                continue
            name_sim = SequenceMatcher(None, want["name"].lower(), c.name.lower()).ratio()
            anc_sim = len(want_anc & set(canc.split("/"))) / max(len(want_anc), 1)
            score = 0.6 * name_sim + 0.4 * anc_sim
            if name_sim >= 0.6 and score > best_score:
                best, best_score = c, score
        return best if best_score >= self.fuzzy_threshold else None

    @property
    def _names(self) -> dict:
        """original_node_id -> node record (name, control_type)."""
        if not hasattr(self, "_name_cache"):
            self._name_cache = {n["original_node_id"]: n for n in self.topo.forest["nodes"].values()}
        return self._name_cache

    # ---- interaction ---------------------------------------------------------------------------
    def _press(self, c: Control, step: int) -> None:
        if not c.enabled:
            raise VisitError("NOT_ENABLED", f"{c.name!r} is disabled (a precondition such as a selection may be missing)", step)
        action = next((a for a in PRESS_ACTIONS if a in c.actions), None)
        if action is None:
            if c.frame is None:
                raise VisitError("NO_ACTION", f"{c.name!r} supports no press action and has no position", step)
            x, y, w, h = c.frame
            inp.click(x + w / 2, y + h / 2)
        else:
            c.el.perform(action)
        time.sleep(self.settle)

    def _enter_text(self, c: Control, text: str, step: int) -> None:
        if c.role not in EDIT_ROLES:
            raise VisitError("NOT_EDITABLE", f"{c.name!r} ({c.control_type}) does not accept text", step)
        if not c.enabled:
            raise VisitError("NOT_ENABLED", f"{c.name!r} is disabled", step)
        c.el.set_attr("AXFocused", True)
        time.sleep(0.2)
        inp.press_keys(self.app.pid, "cmd+a")
        inp.type_text(self.app.pid, text)
        if c.role != "AXTextArea":
            inp.press_keys(self.app.pid, "return")  # commit the field (macOS fields apply on Return)
        time.sleep(self.settle)
