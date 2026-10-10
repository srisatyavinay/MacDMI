"""MCP server (stdio).

    python -m macdmi.server --app com.apple.TextEdit --mode dmi --model-dir models/textedit
"""
from __future__ import annotations

import argparse
import asyncio

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .ax import MacApp, trusted
from .tools import Toolset


def build_server(ts: Toolset) -> Server:
    server = Server(f"macdmi-{ts.mode}")

    @server.list_tools()
    async def _list():
        return [types.Tool(name=s["name"], description=s["description"], inputSchema=s["input_schema"])
                for s in ts.specs()]

    @server.call_tool()
    async def _call(name: str, arguments: dict):
        text = await asyncio.to_thread(ts.call, name, arguments or {})
        return [types.TextContent(type="text", text=text)]

    return server


async def _run(ts: Toolset):
    server = build_server(ts)
    async with stdio_server() as (r, w):
        await server.run(r, w, server.create_initialization_options())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--mode", choices=["imp", "forest", "dmi"], default="dmi")
    ap.add_argument("--model-dir")
    a = ap.parse_args()
    if not trusted():
        raise SystemExit("Accessibility permission is not granted to this process.")
    app = MacApp(a.app)
    app.launch()
    asyncio.run(_run(Toolset(app, a.mode, a.model_dir)))


if __name__ == "__main__":
    main()
