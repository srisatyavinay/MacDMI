import pytest

from macdmi.model.forest import ROOT, build_forest
from macdmi.model.serialize import SerializeConfig, build_id_map, entry_ref_data, further_query, serialize

CFG = SerializeConfig(marked_types={"AXTextField": "Edit"}, container_types=frozenset({"AXMenuButton"}),
                      desc_length=8)


@pytest.fixture
def forest():
    nodes = {
        ROOT: {"name": "Root", "control_type": "Root"},
        "fmt": {"name": "Format Cells", "control_type": "AXMenuButton", "description": "Opens the format dialog"},
        "name": {"name": "Name, first", "control_type": "AXTextField"},
        "ok": {"name": "OK", "control_type": "AXButton"},
    }
    edges = {ROOT: ["fmt"], "fmt": ["name", "ok"], "name": [], "ok": []}
    return build_forest({"nodes": nodes, "edges": edges}, threshold=0)


def test_compact_format(forest):
    ids = build_id_map(forest)
    assert serialize(forest, ids, CFG) == "Root_1[FormatCells(desc:Opens th...)_2[Namefirst(Edit)_3,OK_4]]"
    assert further_query(forest, ids, CFG, [2]) == "FormatCells(desc:Opens th...)_2[Namefirst(Edit)_3,OK_4]"
    with pytest.raises(KeyError):
        further_query(forest, ids, CFG, [42])


def test_entry_ref_data():
    edges = {ROOT: ["A", "B"], "A": ["D"], "B": ["D"], "D": ["x"], "x": []}
    forest = build_forest({"nodes": {u: {"name": u, "control_type": "B"} for u in edges}, "edges": edges}, 0)
    ids = build_id_map(forest)
    sub = ids["D__SUB__1"]
    assert entry_ref_data(forest, ids) == {
        "subtree_roots": [sub],
        "entry_ref_whitelist": {str(sub): sorted([ids["D__REF__1"], ids["D__REF__2"]])},
    }
