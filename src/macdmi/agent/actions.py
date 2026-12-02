"""Execute the AppAgent's actions: UFO2's GUI primitives (all settings) and, in the GUI+DMI settings,
visit / further_query / state & observation interfaces (S4 adds search_controls). Every action returns a
structured record."""
from __future__ import annotations

import json
import time

from ..ax import input as inp
from ..ax.element import AXError
from ..model.serialize import further_query
from ..runtime import interfaces
from .observation import Observation

GUI_FUNCS = {"click_input", "click_on_coordinates", "drag_on_coordinates", "set_edit_text", "keyboard_input",
             "type_text", "wheel_mouse_input"}
DMI_FUNCS = {"visit", "further_query"} | set(interfaces.INTERFACES)
ALLOWED = {"s1": GUI_FUNCS, "s2": GUI_FUNCS, "s3": GUI_FUNCS | DMI_FUNCS, "s4": GUI_FUNCS | DMI_FUNCS | {"search_controls"}}
SEARCH_K = 10  # hits per search_controls call


class ActionError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def parse_args(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    if raw in (None, ""):
        return {}
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ActionError("BAD_ARGS", f"Args is not valid JSON: {e}")
    if not isinstance(val, dict):
        raise ActionError("BAD_ARGS", "Args must be a JSON object")
    return val


class ActionRunner:
    def __init__(self, app, setting: str, executor=None, serialize_cfg=None, search=None):
        self.app, self.setting, self.executor, self.scfg = app, setting, executor, serialize_cfg
        self.search = search  # S4: query -> {"ok", "query", "hits": [[id, score], ...]} (agents.Retrieval.search)

    def check_turn(self, actions: list[dict]) -> str | None:
        """Paper §3.4: visit may not be mixed with other interfaces in one turn."""
        funcs = [a.get("Function", "") for a in actions]
        if "visit" in funcs and len(funcs) > 1:
            return "visit cannot be combined with other APIs in the same response; nothing was executed"
        bad = [f for f in funcs if f not in ALLOWED[self.setting]]
        return f"unknown or unavailable API(s) {bad} in this setting; nothing was executed" if bad else None

    def run(self, action: dict, obs: Observation) -> dict:
        t0 = time.time()
        func, label = action.get("Function", ""), action.get("ControlLabel", "")
        rec = {"function": func, "label": label, "args_raw": action.get("Args", "")}
        try:
            args = parse_args(action.get("Args"))
            rec["args"] = args
            out = getattr(self, f"_{func}", None)
            if out is None and func in interfaces.INTERFACES:
                out = self._interface
            if out is None:
                raise ActionError("UNKNOWN_API", f"no API {func!r}")
            result = out(func, label, args, obs)
            rec.update(ok=bool(result.get("ok", True)), result=result)
            if not rec["ok"]:
                rec["error"] = result.get("error") or {"code": "FAILED", "message": json.dumps(result)[:300]}
        except ActionError as e:
            rec.update(ok=False, error={"code": e.code, "message": str(e)})
        except AXError as e:
            rec.update(ok=False, error={"code": "AX_ERROR", "message": str(e)})
        except (ValueError, KeyError, TypeError) as e:
            rec.update(ok=False, error={"code": "BAD_ARGS", "message": f"{type(e).__name__}: {e}"})
        rec["seconds"] = round(time.time() - t0, 3)
        return rec

    # ---- helpers ------------------------------------------------------------------------------
    def _control(self, label: str, obs: Observation):
        c = obs.controls.get(label)
        if c is None:
            raise ActionError("BAD_LABEL", f"no control labelled {label!r} on the current screen")
        try:
            if c.el.attr("AXRole") is None:
                raise ActionError("STALE_CONTROL", f"control {label!r} is no longer on screen")
        except AXError:
            raise ActionError("STALE_CONTROL", f"control {label!r} is no longer on screen")
        return c

    def _center(self, c) -> tuple[float, float]:
        if c.frame is None:
            raise ActionError("NO_POSITION", f"{c.name!r} has no on-screen position")
        x, y, w, h = c.frame
        return x + w / 2, y + h / 2

    def _window_point(self, fx: float, fy: float, obs: Observation) -> tuple[float, float]:
        if obs.window_frame is None:
            raise ActionError("NO_WINDOW", "no window frame for coordinates")
        if not (0 <= fx <= 1 and 0 <= fy <= 1):
            raise ActionError("BAD_ARGS", "coordinates are fractions between 0 and 1")
        x, y, w, h = obs.window_frame
        return x + fx * w, y + fy * h

    # ---- GUI primitives (UFO2) ------------------------------------------------------------------
    def _click_input(self, func, label, args, obs):
        c = self._control(label, obs)
        inp.click(*self._center(c), button=args.get("button", "left"), double=bool(args.get("double", False)))
        time.sleep(0.5)
        return {"ok": True, "clicked": c.name}

    def _click_on_coordinates(self, func, label, args, obs):
        inp.click(*self._window_point(float(args["x"]), float(args["y"]), obs),
                  button=args.get("button", "left"), double=bool(args.get("double", False)))
        time.sleep(0.5)
        return {"ok": True}

    def _drag_on_coordinates(self, func, label, args, obs):
        a = self._window_point(float(args["start_x"]), float(args["start_y"]), obs)
        b = self._window_point(float(args["end_x"]), float(args["end_y"]), obs)
        inp.drag(*a, *b)
        time.sleep(0.5)
        return {"ok": True}

    def _set_edit_text(self, func, label, args, obs):
        c = self._control(label, obs)
        if c.role not in ("AXTextField", "AXTextArea", "AXComboBox", "AXDateField"):
            raise ActionError("NOT_EDITABLE", f"{c.name!r} ({c.control_type}) is not editable")
        c.el.set_attr("AXFocused", True)
        time.sleep(0.2)
        inp.press_keys(self.app.pid, "cmd+a")
        inp.type_text(self.app.pid, str(args["text"]))
        if c.role != "AXTextArea":
            inp.press_keys(self.app.pid, "return")
        time.sleep(0.4)
        return {"ok": True, "control": c.name}

    def _keyboard_input(self, func, label, args, obs):
        inp.press_keys(self.app.pid, str(args["keys"]), int(args.get("times", 1)))
        time.sleep(0.4)
        return {"ok": True}

    def _type_text(self, func, label, args, obs):
        inp.type_text(self.app.pid, str(args["text"]))
        time.sleep(0.3)
        return {"ok": True}

    def _wheel_mouse_input(self, func, label, args, obs):
        c = self._control(label, obs)
        inp.scroll(*self._center(c), int(args.get("wheel_dist", -3)))
        time.sleep(0.4)
        return {"ok": True}

    # ---- DMI (GUI+DMI settings only) -------------------------------------------------------------
    def _visit(self, func, label, args, obs):
        return self.executor.visit(args.get("target_funcs", []))

    def _further_query(self, func, label, args, obs):
        ids = [int(i) for i in args.get("ids", [])]
        if not ids:
            raise ActionError("BAD_ARGS", "give ids")
        try:
            text = further_query(self.executor.topo.forest, self.executor.topo.id_map, self.scfg, ids)
        except KeyError as e:
            raise ActionError("BAD_ID", str(e))
        return {"ok": True, "structure": text[:20000], "truncated": len(text) > 20000}

    def _search_controls(self, func, label, args, obs):
        query = str(args.get("query", "")).strip()
        if not query:
            raise ActionError("BAD_ARGS", "give a query")
        return self.search(query, SEARCH_K)

    def _interface(self, func, label, args, obs):
        if func == "select_controls":
            els = [self._control(l, obs).el for l in args.pop("labels", [])]
            if not els:
                raise ActionError("BAD_ARGS", "give labels")
            return interfaces.call(func, els)
        return interfaces.call(func, [self._control(label, obs).el], **args)
