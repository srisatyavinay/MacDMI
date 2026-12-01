"""Forest → compact LLM text ``name(type)(desc:...)_id[children]`` (paper §3.3, §4.2).

Ported from upstream ``export_compact_paths`` / ``build_entry_ref_data``. Numeric ids come
from one id map over the *full* forest, so the core topology and ``further_query`` results
share the same ids.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

_NAME_STRIP = str.maketrans("", "", " ,，")


@dataclass(frozen=True)
class SerializeConfig:
    marked_types: dict[str, str]  # control_type → marker shown as name(marker)
    container_types: frozenset[str]  # non-leaf types that get a description
    desc_length: int  # descriptions longer than this are cut and suffixed with "..."
    description_whitelist: tuple[str, ...] = ()  # name keywords whose description is always shown in full


def build_id_map(forest: dict) -> dict[str, int]:
    return {uid: i for i, uid in enumerate(forest["nodes"], start=1)}


def serialize(view: dict, id_map: dict[str, int], cfg: SerializeConfig, roots: list[str] | None = None) -> str:
    """Render ``view`` (the full forest, the core topology, or any sub-forest).

    ``roots`` defaults to every node that is not a child of another node in ``view``.
    """
    nodes, edges = view["nodes"], view["edges"]

    by_name = defaultdict(list)
    for uid, n in nodes.items():
        by_name[n["name"]].append(uid)
    dup_need_desc = {
        uid for group in by_name.values()
        if len(group) > 1 and any(nodes[u]["control_type"] in cfg.container_types for u in group)
        for uid in group
    }
    whitelisted = {
        uid for uid, n in nodes.items()
        if any(k.lower() in n["name"].lower() for k in cfg.description_whitelist)
    }

    def description(uid: str, has_children: bool) -> str | None:
        n = nodes[uid]
        desc = n.get("description") or ""
        if uid in whitelisted or uid in dup_need_desc:
            text = desc if desc.strip() else uid
        elif has_children and n["control_type"] in cfg.container_types and desc.strip():
            text = desc
        else:
            return None
        # one line per tree: a line break inside a description (macOS paper-size descriptions have them)
        # would split the tree text mid-node
        text = " ".join(part.strip() for part in text.splitlines() if part.strip())
        if uid not in whitelisted and len(text) > cfg.desc_length:
            text = text[: cfg.desc_length] + "..."
        return text

    def render(uid: str) -> str:
        n = nodes[uid]
        children = sorted(edges.get(uid, []))
        marker = cfg.marked_types.get(n["control_type"])
        label = n["name"].translate(_NAME_STRIP) + (f"({marker})" if marker else "")
        desc = description(uid, bool(children) or bool(n.get("truncated")))
        if desc is not None:
            label += f"(desc:{desc})"
        label += f"_{id_map[uid]}"
        more = ["..."] if n.get("truncated") else []  # children left out of the core: further_query has them
        return f"{label}[{','.join([render(c) for c in children] + more)}]" if children or more else label

    if roots is None:
        targets = {c for cs in edges.values() for c in cs}
        roots = [u for u in nodes if u not in targets]
    return "\n".join(render(r) for r in roots)


def entry_ref_data(forest: dict, id_map: dict[str, int]) -> dict:
    """Which reference stubs lead into each shared subtree (upstream ``build_entry_ref_data``)."""
    nodes = forest["nodes"]
    refs = defaultdict(list)
    for uid, n in nodes.items():
        if n.get("is_ref"):
            refs[n["ref_to"]].append(id_map[uid])
    roots = {id_map[uid]: n["defines"] for uid, n in nodes.items() if n.get("subtree_root")}
    return {
        "subtree_roots": sorted(roots),
        "entry_ref_whitelist": {str(r): sorted(refs[d]) for r, d in sorted(roots.items())},
    }


def further_query(forest: dict, id_map: dict[str, int], cfg: SerializeConfig, ids: list[int]) -> str:
    """Expand the full structure beneath the given nodes; ``[-1]`` returns the whole forest."""
    if ids == [-1]:
        return serialize(forest, id_map, cfg)
    reverse = {v: k for k, v in id_map.items()}
    unknown = [i for i in ids if i not in reverse]
    if unknown:
        raise KeyError(f"unknown node ids: {unknown}")
    return serialize(forest, id_map, cfg, roots=[reverse[i] for i in ids])
