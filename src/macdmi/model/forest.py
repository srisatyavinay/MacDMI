"""UI Navigation Graph → path-unambiguous forest (paper §3.2).

A UNG is ``{"nodes": {uid: {...}}, "edges": {uid: [child uid, ...]}}`` with a virtual
root ``ROOT``; edges mean "clicking the parent reveals the child".

The forest uses the upstream DMI schema, so every node carries:
``unique_id``, ``original_node_id``, ``parent_node``, ``tree_root_id``, ``navigation_path``.
Shared-subtree roots also have ``subtree_root``/``defines``; reference stubs in other trees
have ``is_ref``/``ref_to``. A node's ``navigation_path`` is the click path of unique ids
from its tree root (exclusive) to itself (inclusive).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

ROOT = "root"


def remove_back_edges(edges: dict[str, list[str]], root: str = ROOT) -> dict[str, list[str]]:
    """Single-source DAG: drop edges that close a cycle in a DFS from ``root``."""
    dag = {u: [] for u in edges}
    state: dict[str, int] = {}  # 1 = on stack, 2 = finished
    stack = [(root, iter(edges[root]))]
    state[root] = 1
    while stack:
        u, children = stack[-1]
        for c in children:
            if state.get(c) == 1:
                continue  # back edge
            dag[u].append(c)
            if c not in state:
                state[c] = 1
                stack.append((c, iter(edges.get(c, []))))
                break
        else:
            state[u] = 2
            stack.pop()
    unreachable = set(edges) - set(state)
    if unreachable:
        raise ValueError(f"{len(unreachable)} nodes unreachable from {root!r}: {sorted(unreachable)[:5]}")
    return dag


def _topological_order(dag: dict[str, list[str]], root: str) -> list[str]:
    order, seen = [], set()

    def visit(u):
        seen.add(u)
        for c in dag[u]:
            if c not in seen:
                visit(c)
        order.append(u)

    visit(root)
    return order[::-1]


def externalized_nodes(dag: dict[str, list[str]], threshold: int, root: str = ROOT) -> set[str]:
    """Cost-based selective externalization, bottom-up in reverse topological order.

    For a merge node, cloning cost = extra nodes created by duplicating its substructure
    along every incoming edge. Above ``threshold`` it becomes a shared subtree.
    """
    indegree = Counter(c for children in dag.values() for c in children)
    size: dict[str, int] = {}
    shared: set[str] = set()
    for u in reversed(_topological_order(dag, root)):
        size[u] = 1 + sum(1 if c in shared else size[c] for c in dag[u])
        if indegree[u] > 1 and (indegree[u] - 1) * size[u] > threshold:
            shared.add(u)
    return shared


@dataclass
class _Instance:
    orig: str
    parent: _Instance | None
    kind: str  # "node" | "ref" | "sub"
    children: list[_Instance] = field(default_factory=list)
    uid: str = ""


def build_forest(ung: dict, threshold: int, root: str = ROOT) -> dict:
    nodes = ung["nodes"]
    dag = remove_back_edges(ung["edges"], root)
    shared = externalized_nodes(dag, threshold, root)

    def expand(inst: _Instance) -> _Instance:
        for c in dag[inst.orig]:
            child = _Instance(c, inst, "ref" if c in shared else "node")
            inst.children.append(child)
            if child.kind == "node":
                expand(child)
        return inst

    trees = [expand(_Instance(root, None, "node"))]
    trees += [expand(_Instance(s, None, "sub")) for s in _topological_order(dag, root) if s in shared]

    instances = [i for t in trees for i in _walk(t)]
    occurrences = Counter(i.orig for i in instances if i.kind == "node")
    seen: Counter = Counter()
    counters = Counter()
    for i in instances:
        if i.kind == "node":
            seen[i.orig] += 1
            i.uid = i.orig if occurrences[i.orig] == 1 else f"{i.orig}_copy{seen[i.orig]}"
        else:
            counters[i.kind] += 1
            i.uid = f"{i.orig}__{i.kind.upper()}__{counters[i.kind]}"

    out_nodes, out_edges = {}, {}
    for tree in trees:
        for i in _walk(tree):
            node = dict(nodes[i.orig])
            node.update(
                unique_id=i.uid,
                original_node_id=i.orig,
                parent_node=i.parent.uid if i.parent else None,
                tree_root_id=tree.uid,
                navigation_path=_path(i),
            )
            if i.kind == "ref":
                node.update(is_ref=True, ref_to=i.orig)
            elif i.kind == "sub":
                node.update(subtree_root=True, defines=i.orig)
            out_nodes[i.uid] = node
            out_edges[i.uid] = [c.uid for c in i.children]
    return {"nodes": out_nodes, "edges": out_edges}


def _walk(inst: _Instance):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _path(inst: _Instance) -> list[str]:
    path = []
    while inst.parent is not None:
        path.append(inst.uid)
        inst = inst.parent
    return path[::-1]
