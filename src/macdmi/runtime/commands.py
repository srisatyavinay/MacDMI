"""The app-independent half of ``visit`` (paper §3.4, §4.3): parse the LLM's command list,
drop navigation (non-leaf) targets, and resolve each target to a unique click path.

Ported from upstream ``parse_json_format`` / ``filter_leaf_nodes_only`` /
``calculate_navigation_path_for_forest``. Unlike upstream, invalid input raises instead of
being skipped, and an invalid ``entry_ref_id`` chain is an error rather than a partial path.
"""
from __future__ import annotations

import json
from dataclasses import dataclass


class CommandError(ValueError):
    pass


@dataclass(frozen=True)
class Command:
    kind: str  # "control" | "edit" | "shortcut"
    id: int | None = None
    text: str | None = None
    shortcut_key: str | None = None
    entry_ref_ids: tuple[int, ...] = ()


@dataclass(frozen=True)
class FurtherQuery:
    ids: tuple[int, ...]  # (-1,) means the whole forest


def _as_id(value, where: str) -> int:
    if isinstance(value, bool):
        raise CommandError(f"{where}: id must be an integer, got {value!r}")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    raise CommandError(f"{where}: id must be an integer, got {value!r}")


def parse_visit(raw: str | list) -> list[Command] | FurtherQuery:
    items = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(items, list) or not items:
        raise CommandError("visit expects a non-empty JSON array of commands")

    if any(isinstance(i, dict) and "further_query" in i for i in items):
        if len(items) != 1 or set(items[0]) != {"further_query"}:
            raise CommandError("further_query must be the only command in a visit call")
        ids = items[0]["further_query"]
        if not isinstance(ids, list) or not ids:
            raise CommandError("further_query expects a non-empty list of node ids")
        return FurtherQuery(tuple(_as_id(i, "further_query") for i in ids))

    commands = []
    for n, item in enumerate(items, start=1):
        where = f"command {n}"
        if not isinstance(item, dict):
            raise CommandError(f"{where}: expected an object, got {item!r}")
        if "shortcut_key" in item:
            if set(item) != {"shortcut_key"} or not item["shortcut_key"]:
                raise CommandError(f"{where}: a shortcut command is exactly {{\"shortcut_key\": \"<keys>\"}}")
            commands.append(Command("shortcut", shortcut_key=str(item["shortcut_key"])))
            continue
        extra = set(item) - {"id", "text", "entry_ref_id"}
        if "id" not in item or extra:
            raise CommandError(f"{where}: expected keys id[, text, entry_ref_id], got {sorted(item)}")
        refs = item.get("entry_ref_id", [])
        if not isinstance(refs, list):
            raise CommandError(f"{where}: entry_ref_id must be a list")
        commands.append(Command(
            "edit" if "text" in item else "control",
            id=_as_id(item["id"], where),
            text=str(item["text"]) if "text" in item else None,
            entry_ref_ids=tuple(_as_id(r, f"{where} entry_ref_id") for r in refs),
        ))
    return commands


TOGGLE_TYPES = {"CheckBox"}  # functional even when they reveal options (macOS deviation, OS_DIFFERENCES §8)


def filter_leaf_targets(commands: list[Command], forest: dict, reverse_id_map: dict[int, str]):
    """Keep only commands that target functional controls: leaves, and toggles. In iWork a checkbox
    shows options when turned on (Bold shows the style's "Update"; a Keynote effect its "Duration"),
    so it gains children in the forest but pressing it is still the function.

    A shortcut block right after a dropped navigation target is dropped too.
    Returns ``(kept, dropped)``.
    """
    kept, dropped = [], []
    drop_shortcuts = False
    for c in commands:
        if c.kind == "shortcut":
            (dropped if drop_shortcuts else kept).append(c)
            continue
        uid = _lookup(c.id, reverse_id_map)
        drop_shortcuts = bool(forest["edges"][uid]) and forest["nodes"][uid].get("control_type") not in TOGGLE_TYPES
        (dropped if drop_shortcuts else kept).append(c)
    return kept, dropped


def resolve_path(command: Command, forest: dict, reverse_id_map: dict[int, str]) -> list[str]:
    """Root-to-target click path (unique ids) for a control/edit command."""
    nodes = forest["nodes"]
    target = nodes[_lookup(command.id, reverse_id_map)]
    tree_root = nodes[target["tree_root_id"]]
    if not tree_root.get("subtree_root"):
        if command.entry_ref_ids:
            raise CommandError(f"node {command.id} is in the main tree; entry_ref_id must be omitted")
        return list(target["navigation_path"])

    if not command.entry_ref_ids:
        raise CommandError(f"node {command.id} is in a shared subtree; entry_ref_id is required")
    roots_by_definition = {n["defines"]: uid for uid, n in nodes.items() if n.get("subtree_root")}
    path: list[str] = []
    expected_tree = None  # the first reference must sit in the main tree
    for n, ref_id in enumerate(command.entry_ref_ids):
        ref = nodes[_lookup(ref_id, reverse_id_map)]
        if not ref.get("is_ref"):
            raise CommandError(f"entry_ref_id[{n}]={ref_id} is not a reference stub")
        in_subtree = nodes[ref["tree_root_id"]].get("subtree_root", False)
        if expected_tree is None and in_subtree:
            raise CommandError(f"entry_ref_id[0]={ref_id} must be in the main tree")
        if expected_tree is not None and ref["tree_root_id"] != expected_tree:
            raise CommandError(f"entry_ref_id[{n}]={ref_id} is not inside the subtree entered by entry_ref_id[{n - 1}]")
        path += ref["navigation_path"]
        expected_tree = roots_by_definition[ref["ref_to"]]
    if target["tree_root_id"] != expected_tree:
        raise CommandError(f"node {command.id} is not inside the subtree entered by the last entry_ref_id")
    return path + target["navigation_path"]


def _lookup(compact_id: int, reverse_id_map: dict[int, str]) -> str:
    if compact_id not in reverse_id_map:
        raise CommandError(f"unknown node id {compact_id}")
    return reverse_id_map[compact_id]
