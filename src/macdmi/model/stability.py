"""RQ1 stability: how much of a published topology survives interface changes.

For each condition the app is reset under that condition and two things are measured:
  - ID stability: the exploration-free control set (whole menu tree + initial window controls) is
    compared with a baseline taken in the same session (% of baseline IDs present, added, removed);
  - replay: the executor navigates to N sampled navigation leaves of the core topology and checks
    each is reached (without activating it); each leaf is replayed in the context it belongs to.
Conditions: relaunch (no change), resize (smaller window), language (UI in French).

    python -m macdmi.model.stability pages [--sample 20]
Writes stability/<app>/<condition>/result.json (+ replay.jsonl).
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from .. import env
from ..ax import input as inp
from ..ax.app import App
from ..ax.element import require_trusted
from ..ax.snapshot import snapshot
from ..runtime.executor import Executor, Topology
from .build import ROOT_DIR, load_config
from .prune import core_topology

CONDITIONS = {
    "relaunch": {"steps": [], "args": None},
    "resize": {"steps": [{"resize": [1100, 760], "wait": 1.0}], "args": None},
    "language": {"steps": [], "args": ["-AppleLanguages", "(fr)"]},
}


def static_ids(app) -> set[str]:
    return {c.uid for c in snapshot(app.element(), closed_menus=True)
            if c.surface in ("menubar", "menu") or (c.surface == "window" and c.focused_window)}


DATA_LIST = 40  # a parent with this many leaf children is a data list (fonts, swatches, paper sizes)


def sample_leaves(topo: Topology, cfg: dict, n: int, seed: int = 585) -> dict[str, list[str]]:
    """Up to n navigation leaves of the core topology (what the agent sees), split evenly over the
    app's contexts; each leaf goes to the first context it is reached in (menu-bar paths: the first
    context). Data-list items and blocklisted controls are not sampled."""
    nodes, edges = topo.forest["nodes"], topo.forest["edges"]
    collapse = {nd["original_node_id"] for nd in nodes.values() if nd["name"] in set(cfg["collapse"])}
    core = core_topology(topo.forest, cfg["core_depth"], collapse)["nodes"]
    data = {c for cs in edges.values() if sum(not edges[x] for x in cs) >= DATA_LIST for c in cs}
    names = [c["name"] for c in cfg["contexts"]]
    by: dict[str, list[str]] = {c: [] for c in names}
    for u in sorted(core):
        nd = nodes[u]
        if edges[u] or nd.get("is_ref") or u in data or topo.blocked(nd["name"]) or nd["control_type"] == "Root":
            continue
        by[(nd.get("contexts") or names)[0]].append(u)
    rng = random.Random(seed)
    return {c: rng.sample(us, min(n // len(names), len(us))) for c, us in by.items()}


def run(app_key: str, n: int, conditions: list[str]) -> list[dict]:
    cfg = load_config(app_key)
    app = App(cfg["bundle"])
    topo = Topology.load(ROOT_DIR / "topologies" / app_key / cfg["version"], cfg["blocklist"])
    fixture = env.FIXTURES / f"stability_{app_key}{env.DOC_EXT.get(cfg['bundle'], '')}"
    first = cfg["contexts"][0]["steps"]
    env.fresh(app, cfg.get("fixture"), fixture, first)
    base = static_ids(app)
    sample = sample_leaves(topo, cfg, n)
    results = []
    for cond in conditions:
        spec = CONDITIONS[cond]
        out = ROOT_DIR / "stability" / app_key / cond
        out.mkdir(parents=True, exist_ok=True)
        replays, now = [], None
        for ctx in cfg["contexts"]:  # each leaf is replayed in the context it belongs to
            env.fresh(app, cfg.get("fixture"), fixture, ctx["steps"] + spec["steps"], launch_args=spec["args"])
            if now is None:
                now = static_ids(app)
            ex = Executor(app, topo)
            for u in sample[ctx["name"]]:
                replays.append({"unique_id": u, "context": ctx["name"], **ex.reach(u)})
                inp.press_keys(app.pid, "escape")
                inp.press_keys(app.pid, "escape")
                try:  # Escape may clear the context's selection; a path press may change the document
                    for step in ctx["steps"]:
                        env.apply_step(app, step)
                except (LookupError, RuntimeError):
                    env.fresh(app, cfg.get("fixture"), fixture, ctx["steps"] + spec["steps"], launch_args=spec["args"])
        (out / "replay.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in replays))
        res = {"app": app_key, "condition": cond, "baseline_ids": len(base), "condition_ids": len(now),
               "ids_unchanged": round(len(base & now) / len(base), 4) if base else None,
               "added": len(now - base), "removed": len(base - now),
               "replay_n": len(replays), "replay_ok": sum(r["ok"] for r in replays),
               "replay_by_context": {c: [sum(r["ok"] for r in replays if r["context"] == c),
                                         sum(r["context"] == c for r in replays)] for c in sample},
               "replay_errors": sorted({(r.get("error") or {}).get("code") for r in replays if not r["ok"]})}
        (out / "result.json").write_text(json.dumps(res, indent=1))
        results.append(res)
        print(json.dumps(res))
    app.quit(force=True)  # the next launch starts without the language argument again
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", choices=["pages", "numbers", "keynote", "calculator"])
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--conditions", nargs="*", default=list(CONDITIONS))
    a = ap.parse_args()
    require_trusted()
    run(a.app, a.sample, a.conditions)


if __name__ == "__main__":
    main()
