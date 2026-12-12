"""Conformance against upstream DMI's Windows Office forests (Excel has shared subtrees).

Run ``python scripts/extract_upstream_topologies.py`` first, then ``pytest -m upstream``.
"""
import json
from pathlib import Path

import pytest

from macdmi.model.forest import ROOT, build_forest
from macdmi.model.serialize import build_id_map, entry_ref_data
from macdmi.runtime.commands import Command, resolve_path

pytestmark = pytest.mark.upstream
DIR = Path(__file__).resolve().parents[1] / "docs" / "reference" / "upstream_topologies"
APPS = ["excel", "word", "powerpoint"]


def load(app):
    forest = json.loads((DIR / f"final_ui_navigation_graph_{app}_processed.json").read_text())
    id_map = json.loads((DIR / f"final_ui_navigation_graph_{app}_processed_id_map.json").read_text())["id_map"]
    return forest, {u: int(i) for u, i in id_map.items()}


def click_paths(forest):
    """Every root-to-node click path in original ids, following reference stubs into subtrees."""
    nodes, edges = forest["nodes"], forest["edges"]
    sub_of = {n["defines"]: u for u, n in nodes.items() if n.get("subtree_root")}
    paths = set()

    def walk(uid, prefix):
        for c in edges[uid]:
            p = prefix + (nodes[c]["original_node_id"],)
            paths.add(p)
            if nodes[c].get("is_ref"):
                walk(sub_of[nodes[c]["ref_to"]], p)
            else:
                walk(c, p)

    walk(ROOT, ())
    return paths


def as_ung(forest):
    nodes = forest["nodes"]
    ung_nodes, ung_edges = {}, {}
    for u, n in nodes.items():
        orig = n["original_node_id"]
        ung_nodes[orig] = {k: n[k] for k in ("name", "control_type")}
        ung_edges.setdefault(orig, [])
        for c in forest["edges"][u]:
            child = nodes[c]["original_node_id"]
            if child not in ung_edges[orig]:
                ung_edges[orig].append(child)
    return {"nodes": ung_nodes, "edges": ung_edges}


@pytest.mark.parametrize("app", APPS)
def test_id_map_matches_upstream(app):
    forest, id_map = load(app)
    assert build_id_map(forest) == id_map


@pytest.mark.parametrize("app", APPS)
def test_every_node_resolves(app):
    forest, id_map = load(app)
    rev = {i: u for u, i in id_map.items()}
    refs = entry_ref_data(forest, id_map)["entry_ref_whitelist"]
    sub_by_uid = {u: str(id_map[u]) for u, n in forest["nodes"].items() if n.get("subtree_root")}
    for uid, node in forest["nodes"].items():
        if uid == ROOT or node.get("subtree_root"):
            continue
        root = node["tree_root_id"]
        entries = [(r,) for r in refs[sub_by_uid[root]]] if root in sub_by_uid else [()]
        for entry in entries:
            path = resolve_path(Command("control", id_map[uid], entry_ref_ids=entry), forest, rev)
            assert path[-1] == uid and all(p in forest["nodes"] for p in path)


@pytest.mark.parametrize("app", APPS)
@pytest.mark.parametrize("threshold", [0, 50, 10**9])
def test_rebuilt_forest_preserves_click_paths(app, threshold):
    upstream, _ = load(app)
    assert click_paths(build_forest(as_ung(upstream), threshold)) == click_paths(upstream)
