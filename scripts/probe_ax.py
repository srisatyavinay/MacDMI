"""Read-only probe of an app's accessibility tree.

Dumps the tree to probe_out/<bundle_id>.json and prints the facts the macOS port
depends on (identifier coverage, descriptions, text/scroll support, tree shape).
Usage: python scripts/probe_ax.py com.microsoft.Word [--max-depth 40] [--max-nodes 20000]
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from macdmi.ax.element import Element, require_trusted

TEXT_ATTRS = ("AXTitle", "AXDescription", "AXHelp", "AXIdentifier", "AXRoleDescription")


def dump(el: Element, depth: int, budget: list[int], max_depth: int) -> dict:
    budget[0] -= 1
    errors: dict = {}  # kAXErrorFailure reads are recorded per node, not fatal (OS_DIFFERENCES §1)
    node = {"role": el.attr("AXRole", errors), "subrole": el.attr("AXSubrole", errors)}
    for a in TEXT_ATTRS:
        v = el.attr(a, errors)
        if v:
            node[a] = str(v)
    value = el.attr("AXValue", errors)
    if value is not None:
        node["AXValue"] = str(value)[:80]
        node["value_settable"] = el.is_settable("AXValue")
    node["enabled"] = el.attr("AXEnabled", errors)
    node["actions"] = el.actions(errors)
    params = el.param_attr_names()
    if params:
        node["param_attrs"] = params
    children = el.children(errors)
    if depth < max_depth and budget[0] > 0:
        node["children"] = [dump(c, depth + 1, budget, max_depth) for c in children if budget[0] > 0]
    elif children:
        node["truncated"] = True
    if errors:
        node["ax_errors"] = errors
    return node


def walk(node: dict):
    yield node
    for c in node.get("children", []):
        yield from walk(c)


def summarize(app: Element, tree: dict) -> dict:
    nodes = list(walk(tree))
    n = len(nodes)
    has = lambda key: sum(1 for x in nodes if x.get(key))
    scrollbars = [x for x in nodes if x["role"] == "AXScrollBar"]
    line_roles = Counter(x["role"] for x in nodes if "AXRangeForLine" in x.get("param_attrs", []))
    windows = app.attr("AXWindows") or []
    return {
        "nodes": n,
        "truncated_nodes": has("truncated"),
        "nodes_with_ax_errors": has("ax_errors"),
        "with_AXIdentifier": has("AXIdentifier"),
        "with_AXTitle": has("AXTitle"),
        "with_AXDescription": has("AXDescription"),
        "with_AXHelp": has("AXHelp"),
        "roles": Counter(x["role"] for x in nodes).most_common(),
        "actions": Counter(a for x in nodes for a in x["actions"]).most_common(),
        "scrollbars": len(scrollbars),
        "scrollbars_value_settable": sum(1 for x in scrollbars if x.get("value_settable")),
        "roles_with_AXRangeForLine": dict(line_roles),
        "windows": [(w.attr("AXRole"), w.attr("AXSubrole"), w.attr("AXTitle"), w.attr("AXModal"))
                    for w in map(Element, windows)],
        "app_attr_names": app.attr_names(),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("bundle_id")
    p.add_argument("--max-depth", type=int, default=40)
    p.add_argument("--max-nodes", type=int, default=20000)
    args = p.parse_args()

    require_trusted()
    app = Element.application(args.bundle_id)
    tree = dump(app, 0, [args.max_nodes], args.max_depth)
    summary = summarize(app, tree)

    out = Path("probe_out")
    out.mkdir(exist_ok=True)
    (out / f"{args.bundle_id}.json").write_text(json.dumps({"summary": summary, "tree": tree}, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
