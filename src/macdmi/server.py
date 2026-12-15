"""MacDMI as an MCP server (stdio): the declarative interface for any MCP client.

    python -m macdmi.server pages        # needs topologies/pages/16.0 (python -m macdmi.model.build pages)

Tools: get_topology, further_query, visit (forest ids); observe (labelled controls of the current
screen); and the state/observation interfaces, which act on labels from the latest observe call.
"""
from __future__ import annotations

import argparse
import asyncio
import json

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .agent.observation import observe
from .ax.app import App
from .ax.element import require_trusted
from .model.build import ROOT_DIR, load_config, serialize_config
from .model.serialize import further_query
from .runtime import interfaces
from .runtime.executor import Executor, Topology

_LABEL = {"type": "string", "description": "control label from the latest observe call, e.g. 'D'"}
TOOLS = {
    "get_topology": ("Core navigation topology of the app: name(type)(desc)_id[children]; leaf ids are functional controls "
                     "usable with visit; plus the reference stubs that lead into shared subtrees.", {}),
    "further_query": ("Full structure below the given forest ids ([-1] = whole forest).",
                      {"ids": {"type": "array", "items": {"type": "integer"}}}),
    "visit": ("Declare functional controls to access, in order; navigation is done for you. Items: {\"id\": n}, "
              "{\"id\": n, \"text\": \"...\"} for Edit controls, {\"id\": n, \"entry_ref_id\": [ref, ...]} inside shared "
              "subtrees, {\"shortcut_key\": \"cmd+s\"}.", {"target_funcs": {"type": "array", "items": {"type": "object"}}}),
    "observe": ("Label the controls on the current screen (labels are letters; they change after every observe).", {}),
    "select_lines": ("Select lines start..end (1-based) of a text control.",
                     {"label": _LABEL, "start": {"type": "integer"}, "end": {"type": "integer"}}),
    "select_paragraphs": ("Select non-empty paragraphs start..end (1-based) of a text control.",
                          {"label": _LABEL, "start": {"type": "integer"}, "end": {"type": "integer"}}),
    "select_controls": ("Select one or more controls (e.g. canvas objects).", {"labels": {"type": "array", "items": _LABEL}}),
    "set_scrollbar_pos": ("Scroll the scroll area containing a control to percentages (0-100).",
                          {"label": _LABEL, "vertical": {"type": "number"}, "horizontal": {"type": "number"}}),
    "get_texts": ("Full text of a control (and its descendants).", {"label": _LABEL}),
    "set_toggle_state": ("Set a checkbox / toggle on or off.", {"label": _LABEL, "on": {"type": "boolean"}}),
    "set_texts": ("Set the value of a text control.", {"label": _LABEL, "text": {"type": "string"}}),
}
REQUIRED = {"further_query": ["ids"], "visit": ["target_funcs"], "select_lines": ["label", "start"],
            "select_paragraphs": ["label", "start"], "select_controls": ["labels"], "set_scrollbar_pos": ["label"],
            "get_texts": ["label"], "set_toggle_state": ["label", "on"], "set_texts": ["label", "text"]}


class Session:
    def __init__(self, app_key: str):
        cfg = load_config(app_key)
        self.app = App(cfg["bundle"])
        self.topo = Topology.load(ROOT_DIR / "topologies" / app_key / cfg["version"], cfg["blocklist"])
        self.executor = Executor(self.app, self.topo)
        self.scfg = serialize_config(cfg)
        self.obs = None

    def call(self, name: str, args: dict) -> dict:
        if name == "get_topology":
            return {"topology": self.topo.core_text, "entry_refs": self.topo.entry_refs}
        if name == "further_query":
            return {"structure": further_query(self.topo.forest, self.topo.id_map, self.scfg, args["ids"])}
        if name == "visit":
            return self.executor.visit(args["target_funcs"])
        if name == "observe":
            self.obs = observe(self.app, screenshot=False)
            return {"controls": self.obs.control_info}
        if self.obs is None:
            return {"ok": False, "error": {"code": "NO_OBSERVATION", "message": "call observe first"}}
        labels = args.pop("labels", None) or [args.pop("label")]
        missing = [l for l in labels if l not in self.obs.controls]
        if missing:
            return {"ok": False, "error": {"code": "BAD_LABEL", "message": f"unknown labels {missing}; call observe again"}}
        return interfaces.call(name, [self.obs.controls[l].el for l in labels], **args)


def build_server(session: Session) -> Server:
    server = Server("macdmi")

    @server.list_tools()
    async def _list():
        return [types.Tool(name=n, description=d, inputSchema={"type": "object", "properties": p,
                                                               "required": REQUIRED.get(n, [])})
                for n, (d, p) in TOOLS.items()]

    @server.call_tool()
    async def _call(name: str, arguments: dict):
        result = await asyncio.to_thread(session.call, name, dict(arguments or {}))
        return [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False, default=str))]

    return server


async def _serve(session: Session):
    server = build_server(session)
    async with stdio_server() as (r, w):
        await server.run(r, w, server.create_initialization_options())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", choices=["pages", "numbers", "keynote"])
    a = ap.parse_args()
    require_trusted()
    asyncio.run(_serve(Session(a.app)))


if __name__ == "__main__":
    main()
