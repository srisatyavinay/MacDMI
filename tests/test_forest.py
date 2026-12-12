import pytest

from macdmi.model.forest import ROOT, build_forest, externalized_nodes, remove_back_edges
from macdmi.model.prune import core_topology


def ung(edges):
    names = set(edges) | {c for cs in edges.values() for c in cs}
    return {"nodes": {u: {"name": u, "control_type": "Button"} for u in names},
            "edges": {u: edges.get(u, []) for u in names}}


# root → A, B; both A and B open dialog D, which holds leaves x, y.
MERGE = {ROOT: ["A", "B"], "A": ["D"], "B": ["D"], "D": ["x", "y"]}


def test_back_edges_removed():
    dag = remove_back_edges({ROOT: ["A"], "A": ["B"], "B": ["A", "C"], "C": []})
    assert dag == {ROOT: ["A"], "A": ["B"], "B": ["C"], "C": []}


def test_unreachable_nodes_rejected():
    with pytest.raises(ValueError, match="unreachable"):
        remove_back_edges({ROOT: [], "A": []})


def test_cheap_merge_is_cloned():
    forest = build_forest(ung(MERGE), threshold=3)  # cloning D costs 1 * 3 nodes
    nodes = forest["nodes"]
    assert {u for u in nodes if u.startswith("D")} == {"D_copy1", "D_copy2"}
    assert nodes["x_copy2"]["navigation_path"] == ["B", "D_copy2", "x_copy2"]
    assert not any(n.get("is_ref") for n in nodes.values())


def test_costly_merge_is_externalized():
    forest = build_forest(ung(MERGE), threshold=2)
    nodes = forest["nodes"]
    assert externalized_nodes(remove_back_edges(ung(MERGE)["edges"]), 2) == {"D"}
    sub = nodes["D__SUB__1"]
    assert sub["subtree_root"] and sub["defines"] == "D" and sub["navigation_path"] == []
    refs = [u for u, n in nodes.items() if n.get("is_ref")]
    assert sorted(nodes[r]["navigation_path"] for r in refs) == [["A", "D__REF__1"], ["B", "D__REF__2"]]
    assert all(forest["edges"][r] == [] for r in refs)
    assert nodes["x"]["navigation_path"] == ["x"] and nodes["x"]["tree_root_id"] == "D__SUB__1"


def test_every_node_has_one_consistent_path():
    forest = build_forest(ung({ROOT: ["A", "B", "C"], "A": ["D"], "B": ["D"], "C": ["D", "E"],
                               "D": ["E", "x"], "E": ["y", "z"]}), threshold=4)
    nodes, edges = forest["nodes"], forest["edges"]
    parents = {c: p for p, cs in edges.items() for c in cs}
    for uid, n in nodes.items():
        path = n["navigation_path"]
        assert (path[-1] == uid) if path else (uid == ROOT or n.get("subtree_root"))
        assert all(parents[b] == a for a, b in zip(path, path[1:]))


def test_core_topology_limits_depth_and_drops_orphan_subtrees():
    forest = build_forest(ung({ROOT: ["A", "B"], "A": ["P"], "B": ["P"], "P": ["Q"],
                               "Q": ["D"], "D": ["x", "y", "z"]}), threshold=0)
    assert core_topology(forest, depth=9, collapse=set())["nodes"].keys() == forest["nodes"].keys()
    core = core_topology(forest, depth=1, collapse=set())
    assert "Q" not in core["nodes"] and "D__SUB__2" not in core["nodes"]  # D's only ref was inside P


def test_core_topology_collapses_enumerations():
    forest = build_forest(ung({ROOT: ["Fonts"], "Fonts": ["Arial", "Times"]}), threshold=0)
    core = core_topology(forest, depth=6, collapse={"Fonts"})
    assert set(core["nodes"]) == {ROOT, "Fonts"} and core["edges"]["Fonts"] == []
