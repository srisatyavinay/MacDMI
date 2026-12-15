"""Core topology: a limited-depth view of the forest given to the LLM by default (paper §3.3)."""
from __future__ import annotations


def core_topology(forest: dict, depth: int, collapse: set[str]) -> dict:
    """Keep nodes at most ``depth`` clicks below their tree root.

    Nodes whose ``original_node_id`` is in ``collapse`` (large enumerations, manually chosen)
    are kept but their descendants are dropped. Shared subtrees that no remaining reference
    stub points to are dropped as well.
    """
    nodes = forest["nodes"]

    def keep(uid: str) -> bool:
        path = nodes[uid]["navigation_path"]
        return len(path) <= depth and not any(nodes[a]["original_node_id"] in collapse for a in path[:-1])

    kept = {u for u in nodes if keep(u)}
    while True:  # dropping a subtree can orphan subtrees referenced only from inside it
        live = {nodes[u]["ref_to"] for u in kept if nodes[u].get("is_ref")}
        dead = {u for u in kept if nodes[u].get("subtree_root") and nodes[u]["defines"] not in live}
        if not dead:
            break
        kept = {u for u in kept if nodes[u]["tree_root_id"] not in dead}

    # a kept node that lost children (collapse list or depth limit) is marked, so the serializer can
    # show that further_query has more (the paper leaves the rendering open; OS_DIFFERENCES §8)
    cut = {u for u in kept if any(c not in kept for c in forest["edges"][u]) and not nodes[u].get("is_ref")}
    return {
        "nodes": {u: ({**n, "truncated": True} if u in cut else n) for u, n in nodes.items() if u in kept},
        "edges": {u: [c for c in forest["edges"][u] if c in kept] for u in nodes if u in kept},
    }
