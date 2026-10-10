"""The three tool-sets (S1 imp, S2 forest, S3 dmi) behind one schema source.

Used by the MCP server (server.py) and imported directly by the eval harness,
so both see identical tool names, descriptions and behaviour.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import graph as G
from .dmi import DMI
from .extract import render, snapshot
from .resolver import DMIError

MODES = ("imp", "forest", "dmi")

_ID = {"type": "string", "description": "control id from the tree, e.g. a3f9c01b"}

SCHEMAS = {
    "get_tree": {
        "description": "Return the app's current accessibility tree: one line per control, "
                       "[id] Role \"label\" =value. Menus appear only while open.",
        "input_schema": {"type": "object", "properties": {}},
    },
    "click": {
        "description": "Click (AXPress) a control by id. Returns ok or an error.",
        "input_schema": {"type": "object", "properties": {"id": _ID}, "required": ["id"]},
    },
    "type_text": {
        "description": "Focus a control by id (optional) and type text into it with the keyboard.",
        "input_schema": {"type": "object", "properties": {"id": _ID, "text": {"type": "string"}}, "required": ["text"]},
    },
    "press_key": {
        "description": "Press a key or shortcut, e.g. 'cmd+a', 'escape', 'return'.",
        "input_schema": {"type": "object", "properties": {"keys": {"type": "string"}}, "required": ["keys"]},
    },
    "get_model": {
        "description": "Return the app's control model: the current window controls plus the full "
                       "navigation structure (every menu item with the path that reaches it). "
                       "Use the ids with `declare`; navigation is done for you.",
        "input_schema": {"type": "object", "properties": {}},
    },
    "declare": {
        "description": "Declare what you want; deterministic code navigates, acts and verifies. "
                       "Pass a list of declarations, executed in order, stopping at the first failure. "
                       "Each is one of {\"access\": id} (reach and activate), "
                       "{\"set_state\": id, \"value\": true|false|text} (set and verify), "
                       "{\"observe\": id} (read state).",
        "input_schema": {"type": "object", "properties": {"declarations": {"type": "array", "items": {"type": "object"}}},
                         "required": ["declarations"]},
    },
}

MODE_TOOLS = {
    "imp": ["get_tree", "click", "type_text", "press_key"],
    "forest": ["get_tree", "click", "type_text", "press_key"],
    "dmi": ["get_model", "declare", "type_text", "press_key"],
}


class Toolset:
    def __init__(self, app, mode: str, model_dir: str | Path | None = None):
        assert mode in MODES, mode
        self.app, self.mode = app, mode
        self.graph = self.forest = None
        if mode != "imp":
            if model_dir is None:
                raise ValueError(f"mode {mode!r} needs a navigation model (--model-dir)")
            self.graph, self.forest = G.load(model_dir)
        self.dmi = DMI(app, self.forest, self.graph) if mode == "dmi" else None

    def specs(self) -> list[dict]:
        """Anthropic-style tool definitions."""
        return [{"name": n, **SCHEMAS[n]} for n in MODE_TOOLS[self.mode]]

    def call(self, name: str, args: dict) -> str:
        if name not in MODE_TOOLS[self.mode]:
            return f"error: unknown tool {name}"
        try:
            return getattr(self, "_" + name)(**args)
        except DMIError as e:
            return json.dumps({"ok": False, "error": e.to_dict()})
        except Exception as e:  # keep the agent loop alive; the message is data for the failure analysis
            return f"error: {type(e).__name__}: {e}"

    # ---- imperative tools -------------------------------------------------
    def _get_tree(self) -> str:
        text = render(snapshot(self.app), visible_only=True)
        if self.mode == "forest":
            text += "\n\n# Navigation structure (how to reach each control)\n" + G.outline(self.graph, self.forest)
        return text

    def _click(self, id: str) -> str:
        snap = snapshot(self.app)
        if id not in snap:
            return "error: no such control on screen (menus must be opened first)"
        c = snap.controls[id]
        if not c.enabled:
            return f"error: {c.label!r} is disabled"
        ok = snap.nodes[id].press()
        self.app.wait(0.3)
        return "ok" if ok else "error: press rejected"

    def _type_text(self, text: str, id: str | None = None) -> str:
        if id:
            snap = snapshot(self.app)
            if id not in snap:
                return "error: no such control on screen"
            snap.nodes[id].focus()
        self.app.type_text(text)
        return "ok"

    def _press_key(self, keys: str) -> str:
        self.app.press_keys(keys)
        return "ok"

    # ---- declarative tools ------------------------------------------------
    def _get_model(self) -> str:
        return (render(snapshot(self.app), visible_only=True) +
                "\n\n# Navigation structure (use these ids with declare)\n" + G.outline(self.graph, self.forest))

    def _declare(self, declarations: list) -> str:
        return json.dumps(self.dmi.declare(declarations), ensure_ascii=False)
