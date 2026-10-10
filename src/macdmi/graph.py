"""UI Navigation Graph -> navigation forest (proposal section 4.2).

Edges are (src, dst, kind):
  reveal    activating src makes dst reachable (menu bar item -> its menu items,
            "Settings..." -> the settings window, tab -> tab content)
  contains  dst is part of src's container; no action on src is needed

A forest gives every control exactly one parent, hence one unambiguous path:
the ordered list of controls that must be activated before the control can be
reached. Alternative routes are kept in alt_paths as a fallback hook.
"""
from __future__ import annotations

import heapq
import json
from pathlib import Path


def build_forest(graph: dict) -> dict:
    nodes = graph["nodes"]
    incoming: dict[str, list[tuple[str, str]]] = {}
    for e in graph["edges"]:
        if e["src"] in nodes and e["dst"] in nodes:
            incoming.setdefault(e["dst"], []).append((e["src"], e["kind"]))

    # Dijkstra over the graph: cost = number of reveal actions, contains edges are free.
    # Cycle-safe, deterministic (ties broken by stable id order).
    dist: dict[str, int] = {}
    via: dict[str, dict] = {}
    heap: list[tuple[int, str]] = []
    outgoing: dict[str, list[tuple[str, str]]] = {}
    for dst, srcs in incoming.items():
        for src, kind in srcs:
            outgoing.setdefault(src, []).append((dst, kind))
    seeds = [n for n in sorted(nodes) if n not in incoming]
    done: set[str] = set()

    def run(seed_list):
        for sd in seed_list:
            dist[sd] = 0
            heapq.heappush(heap, (0, sd))
        while heap:
            d, n = heapq.heappop(heap)
            if n in done:
                continue
            done.add(n)
            for dst, kind in sorted(outgoing.get(n, [])):
                nd = d + (kind == "reveal")
                if dst not in done and (dst not in dist or (nd, n) < (dist[dst], via[dst]["src"])):
                    dist[dst], via[dst] = nd, {"src": n, "kind": kind}
                    heapq.heappush(heap, (nd, dst))

    run(seeds)
    for n in sorted(nodes):  # nodes only reachable through cycles: seed deterministically
        if n not in done:
            run([n])

    path: dict[str, list[str]] = {}

    def path_of(n, guard=()):
        if n in path:
            return path[n]
        if n not in via or n in guard:
            return []
        v = via[n]
        path[n] = path_of(v["src"], guard + (n,)) + ([v["src"]] if v["kind"] == "reveal" else [])
        return path[n]

    for n in nodes:
        path_of(n)
    alt: dict[str, list[list[str]]] = {}
    for dst, srcs in incoming.items():
        for src, kind in sorted(srcs):
            if dst in via and src != via[dst]["src"] and dst not in path_of(src):
                alt.setdefault(dst, []).append(path_of(src) + ([src] if kind == "reveal" else []))
    roots = [n for n in nodes if n not in via]
    return {"roots": roots, "via": via, "path": path, "alt_paths": alt}


def outline(graph: dict, forest: dict, only_menu: bool = True) -> str:
    """Navigation structure as text for the LLM (S2/S3 prompt)."""
    nodes = graph["nodes"]
    lines = []
    for cid, n in nodes.items():
        if only_menu and n["kind"] != "menu" and not forest["path"].get(cid):
            continue
        steps = " > ".join(nodes[s]["label"] for s in forest["path"].get(cid, []) if s in nodes)
        where = f"via {steps}" if steps else "always reachable"
        if n["role"] in ("MenuBarItem",) and not steps:
            where = "menu bar"
        mark = f" [{n['mark']}]" if n.get("mark") else ""
        lines.append(f"[{cid}] {n['role']} \"{n['label']}\"{mark}  <- {where}")
    return "\n".join(lines)


def validate(graph: dict, forest: dict) -> list[str]:
    """Forest invariants: exactly one parent, no cycles, every path step exists."""
    errs = []
    for n in graph["nodes"]:
        seen, cur = set(), n
        while cur in forest["via"]:
            if cur in seen:
                errs.append(f"cycle at {cur}")
                break
            seen.add(cur)
            cur = forest["via"][cur]["src"]
        for s in forest["path"].get(n, []):
            if s not in graph["nodes"]:
                errs.append(f"{n}: unknown path step {s}")
    return errs


def save(dirpath: str | Path, graph: dict, forest: dict):
    d = Path(dirpath)
    d.mkdir(parents=True, exist_ok=True)
    (d / "graph.json").write_text(json.dumps(graph, indent=1, ensure_ascii=False))
    (d / "forest.json").write_text(json.dumps(forest, indent=1, ensure_ascii=False))


def load(dirpath: str | Path) -> tuple[dict, dict]:
    d = Path(dirpath)
    return json.loads((d / "graph.json").read_text()), json.loads((d / "forest.json").read_text())
