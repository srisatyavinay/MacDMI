"""RQ1 stability: how much of a published topology survives interface changes.

For each condition the app is reset under that condition and two things are measured:
  - ID stability: the exploration-free control set (whole menu tree + initial window controls) is
    compared with a baseline taken in the same session (% of baseline IDs present, added, removed);
  - replay: the executor navigates to N sampled leaves of the published forest and checks each is
    reached (without activating it).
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

CONDITIONS = {
    "relaunch": {"steps": [], "args": None},
    "resize": {"steps": [{"resize": [1100, 760], "wait": 1.0}], "args": None},
    "language": {"steps": [], "args": ["-AppleLanguages", "(fr)"]},
}


def static_ids(app) -> set[str]:
    return {c.uid for c in snapshot(app.element(), closed_menus=True)
            if c.surface in ("menubar", "menu") or (c.surface == "window" and c.focused_window)}


def sample_leaves(topo: Topology, n: int, seed: int = 585) -> list[str]:
    nodes = topo.forest["nodes"]
    leaves = sorted(u for u, nd in nodes.items() if not topo.forest["edges"][u] and not nd.get("is_ref")
                    and nd.get("navigation_path") and not topo.blocked(nd["name"]))
    return random.Random(seed).sample(leaves, min(n, len(leaves)))


def run(app_key: str, n: int, conditions: list[str]) -> list[dict]:
    cfg = load_config(app_key)
    app = App(cfg["bundle"])
    topo = Topology.load(ROOT_DIR / "topologies" / app_key / cfg["version"], cfg["blocklist"])
    fixture = env.FIXTURES / f"stability_{app_key}{env.DOC_EXT[cfg['bundle']]}"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    steps0 = cfg["contexts"][0]["steps"]
    env.fresh(app, cfg["fixture"], fixture, steps0)
    base = static_ids(app)
    leaves = sample_leaves(topo, n)
    results = []
    for cond in conditions:
        spec = CONDITIONS[cond]
        env.fresh(app, cfg["fixture"], fixture, steps0 + spec["steps"], launch_args=spec["args"])
        now = static_ids(app)
        out = ROOT_DIR / "stability" / app_key / cond
        out.mkdir(parents=True, exist_ok=True)
        ex = Executor(app, topo)
        replays = []
        for u in leaves:
            r = ex.reach(u)
            replays.append({"unique_id": u, **r})
            inp.press_keys(app.pid, "escape")
            inp.press_keys(app.pid, "escape")
        (out / "replay.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in replays))
        res = {"app": app_key, "condition": cond, "baseline_ids": len(base), "condition_ids": len(now),
               "ids_unchanged": round(len(base & now) / len(base), 4) if base else None,
               "added": len(now - base), "removed": len(base - now),
               "replay_n": len(replays), "replay_ok": sum(r["ok"] for r in replays),
               "replay_errors": sorted({(r.get("error") or {}).get("code") for r in replays if not r["ok"]})}
        (out / "result.json").write_text(json.dumps(res, indent=1))
        results.append(res)
        print(json.dumps(res))
    app.quit(force=True)  # the next launch starts without the language argument again
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", choices=["pages", "numbers", "keynote"])
    ap.add_argument("--sample", type=int, default=20)
    ap.add_argument("--conditions", nargs="*", default=list(CONDITIONS))
    a = ap.parse_args()
    require_trusted()
    run(a.app, a.sample, a.conditions)


if __name__ == "__main__":
    main()
