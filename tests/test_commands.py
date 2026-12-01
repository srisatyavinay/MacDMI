import pytest

from macdmi.model.forest import ROOT, build_forest
from macdmi.model.serialize import build_id_map
from macdmi.runtime.commands import (
    Command, CommandError, FurtherQuery, filter_leaf_targets, parse_visit, resolve_path,
)


@pytest.fixture
def forest():
    edges = {ROOT: ["A", "B"], "A": ["D"], "B": ["D"], "D": ["x", "y"], "x": [], "y": []}
    ung = {"nodes": {u: {"name": u, "control_type": "Button"} for u in edges}, "edges": edges}
    return build_forest(ung, threshold=0)


@pytest.fixture
def rev(forest):
    return {i: u for u, i in build_id_map(forest).items()}


def nid(rev, uid):
    return next(i for i, u in rev.items() if u == uid)


def test_parse_commands():
    cmds = parse_visit('[{"id": 3}, {"id": "4", "text": "hi"}, {"shortcut_key": "cmd+s"}, {"id": 5, "entry_ref_id": [2]}]')
    assert cmds == [Command("control", 3), Command("edit", 4, text="hi"),
                    Command("shortcut", shortcut_key="cmd+s"), Command("control", 5, entry_ref_ids=(2,))]


@pytest.mark.parametrize("raw", ["[]", "{}", '[{"name": "x"}]', '[{"id": "abc"}]', '[{"id": true}]',
                                 '[{"id": 1, "entry_ref_id": 2}]', '[{"shortcut_key": ""}]', '[3]'])
def test_parse_rejects_invalid(raw):
    with pytest.raises(CommandError):
        parse_visit(raw)


def test_further_query_is_exclusive():
    assert parse_visit('[{"further_query": [-1]}]') == FurtherQuery((-1,))
    with pytest.raises(CommandError):
        parse_visit('[{"further_query": [4]}, {"id": 2}]')


def test_leaf_filter_drops_navigation_and_its_shortcuts(forest, rev):
    a, x = nid(rev, "A"), nid(rev, "x")
    cmds = [Command("control", a), Command("shortcut", shortcut_key="enter"), Command("control", x),
            Command("shortcut", shortcut_key="enter")]
    kept, dropped = filter_leaf_targets(cmds, forest, rev)
    assert kept == cmds[2:] and dropped == cmds[:2]


def test_resolve_main_tree_and_subtree(forest, rev):
    assert resolve_path(Command("control", nid(rev, "A")), forest, rev) == ["A"]
    ref_b = nid(rev, "D__REF__2")
    path = resolve_path(Command("control", nid(rev, "y"), entry_ref_ids=(ref_b,)), forest, rev)
    assert path == ["B", "D__REF__2", "y"]


def test_resolve_rejects_bad_entry_refs(forest, rev):
    y = nid(rev, "y")
    for refs in [(), (nid(rev, "A"),), (999,)]:
        with pytest.raises(CommandError):
            resolve_path(Command("control", y, entry_ref_ids=refs), forest, rev)
    with pytest.raises(CommandError):
        resolve_path(Command("control", nid(rev, "A"), entry_ref_ids=(nid(rev, "D__REF__1"),)), forest, rev)


def test_checkbox_with_revealed_options_is_still_a_target():
    """A toggle that shows options when on (iWork Bold -> style "Update") stays a visit target."""
    from macdmi.model.forest import ROOT, build_forest
    from macdmi.model.serialize import build_id_map
    from macdmi.runtime.commands import filter_leaf_targets, parse_visit
    edges = {ROOT: ["fmt"], "fmt": ["bold", "tab"], "bold": ["upd"], "tab": ["x"], "upd": [], "x": []}
    types = {"fmt": "RadioButton", "bold": "CheckBox", "tab": "RadioButton", "upd": "Button", "x": "Button"}
    nodes = {u: {"name": u, "control_type": types.get(u, "Root")} for u in edges}
    forest = build_forest({"nodes": nodes, "edges": edges}, threshold=50)
    ids = build_id_map(forest)
    rev = {v: k for k, v in ids.items()}
    kept, dropped = filter_leaf_targets(parse_visit(f'[{{"id": {ids["bold"]}}}, {{"id": {ids["tab"]}}}]'), forest, rev)
    assert [rev[c.id] for c in kept] == ["bold"] and [rev[c.id] for c in dropped] == ["tab"]
