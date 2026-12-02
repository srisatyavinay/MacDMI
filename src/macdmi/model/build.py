"""Crawl an app and publish its topology (UNG -> forest -> core -> text) plus RQ1 build metrics.

    python -m macdmi.model.build pages [--budget 600] [--out topologies]   # no --budget: no time cap
    python -m macdmi.model.build pages --republish   # re-apply the current config to the stored UNG
    python -m macdmi.model.build pages --resume      # continue a stored crawl: skip probed candidates
    python -m macdmi.model.build pages --baselines   # record each context's start screen (older crawls), republish

Writes topologies/<app>/<version>/: ung.json, forest.json, id_map.json, entry_refs.json, core.txt,
full.txt, observed.json, crawl_meta.json.
"""
from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import tiktoken
import yaml

from .. import env
from ..ax.app import App
from ..ax.element import require_trusted
from .crawl import CrawlConfig, Crawler, reachable
from .forest import ROOT, build_forest, remove_back_edges
from .prune import core_topology
from .serialize import SerializeConfig, build_id_map, entry_ref_data, serialize

ROOT_DIR = Path(__file__).resolve().parents[3]
CONFIGS = ROOT_DIR / "configs" / "apps"


def load_config(app: str) -> dict:
    cfg = yaml.safe_load((CONFIGS / "common.yaml").read_text())
    cfg.update(yaml.safe_load((CONFIGS / f"{app}.yaml").read_text()))
    return cfg


def serialize_config(cfg: dict) -> SerializeConfig:
    return SerializeConfig(marked_types=cfg["marked_types"], container_types=frozenset(cfg["container_types"]),
                           desc_length=cfg["desc_length"])


def count_tokens(text: str) -> int:
    """o200k_base, the tokenizer the paper used for its overhead numbers (§5.4)."""
    return len(tiktoken.get_encoding("o200k_base").encode(text))


def crawl_config(cfg: dict, budget_s: float | None = None) -> CrawlConfig:
    return CrawlConfig(cfg["blocklist"], cfg["excluded_submenus"], cfg.get("openers", []), cfg.get("leaf_windows", []),
                       cfg.get("galleries", []), cfg.get("inserters", []), cfg["max_depth"], cfg["settle"], budget_s)


def apply_rules(ung: dict, cfg: dict) -> tuple[dict, dict]:
    """The crawl-time rules applied to a stored UNG, so a config change needs no re-crawl: blocklisted
    nodes are dropped, gallery thumbnails lose what opening them revealed, inserter buttons lose everything
    they revealed. Returns (ung, newly blocked)."""
    ccfg = crawl_config(cfg)
    nodes, edges = dict(ung["nodes"]), {u: list(cs) for u, cs in ung["edges"].items()}
    blocked = {u: {"name": n["name"], "role": n.get("role"), "path": []} for u, n in nodes.items()
               if u != ROOT and ccfg.blocked_name(n["name"])}
    for u in blocked:
        nodes.pop(u)
        edges.pop(u, None)
    for u, cs in edges.items():
        edges[u] = [c for c in cs if c not in blocked]
    for u, n in nodes.items():
        if n["control_type"] == "Button" and n["name"] in ccfg.galleries:
            for t in edges.get(u, []):
                edges[t] = []
        if n["control_type"] == "Button" and n["name"] in ccfg.inserters:
            edges[u] = []
    return reachable({"nodes": nodes, "edges": edges}), blocked


def tag_contexts(ung: dict, contexts: list[dict]) -> None:
    """Set node["contexts"]: the contexts in which the node can be reached ([] = any). A node hangs
    off root controls: a menu-bar item makes it reachable anywhere; a window control on a context's
    start screen ties it to that context; a window root that no baseline holds (its id differs from
    the crawl's) adds nothing."""
    where: dict[str, set] = {}
    for c in contexts:
        for u in c.get("baseline", []):
            where.setdefault(u, set()).add(c["name"])
    tags: dict[str, set] = {}
    for r in ung["edges"][ROOT]:
        ctx = {"*"} if ung["nodes"][r]["control_type"] == "MenuBarItem" else where.get(r, set())
        stack, seen = [r], set()
        while stack:
            u = stack.pop()
            if u not in seen:
                seen.add(u)
                tags.setdefault(u, set()).update(ctx)
                stack += ung["edges"].get(u, [])
    for u, t in tags.items():
        ung["nodes"][u]["contexts"] = [] if "*" in t else sorted(t)


def publish(ung: dict, cfg: dict) -> dict:
    """Forest, core topology and serialized text for a UNG (no app access)."""
    forest = build_forest(ung, cfg["threshold"])
    collapse = {u for u, n in ung["nodes"].items() if n["name"] in set(cfg.get("collapse", []))}
    core = core_topology(forest, cfg["core_depth"], collapse)
    id_map = build_id_map(forest)
    scfg = serialize_config(cfg)
    return {"forest": forest, "core": core, "id_map": id_map, "entry_refs": entry_ref_data(forest, id_map),
            "core_text": serialize(core, id_map, scfg), "full_text": serialize(forest, id_map, scfg)}


def build_metrics(raw_ung: dict, ung: dict, pub: dict, crawler_meta: dict, observed: dict, blocked: dict) -> dict:
    nodes = [u for u in ung["nodes"] if u != ROOT]
    indeg = Counter(c for cs in ung["edges"].values() for c in cs)
    dag = remove_back_edges(ung["edges"])
    fnodes = pub["forest"]["nodes"]
    core_n = len(pub["core"]["nodes"]) - 1
    core_tokens = count_tokens(pub["core_text"])
    ax_errors = sum(1 for n in observed.values() if n.get("ax_errors"))
    return {
        "ung_nodes": len(nodes), "ung_edges": sum(map(len, ung["edges"].values())),
        "merge_nodes": sum(1 for u in nodes if indeg[u] > 1),
        "back_edges_removed": sum(map(len, ung["edges"].values())) - sum(map(len, dag.values())),
        "unreachable_dropped": sum(1 for u in raw_ung["nodes"] if u not in ung["nodes"] and u not in blocked),
        "forest_nodes": len(fnodes) - 1,
        "clones": sum(1 for u in fnodes if "_copy" in u),
        "shared_subtrees": sum(1 for n in fnodes.values() if n.get("subtree_root")),
        "ref_stubs": sum(1 for n in fnodes.values() if n.get("is_ref")),
        "core_nodes": core_n, "core_tokens": core_tokens, "full_tokens": count_tokens(pub["full_text"]),
        "tokens_per_control": round(core_tokens / core_n, 2) if core_n else None,
        "observed_controls": len(observed), "blocked_controls": len(blocked),
        "coverage": round(len(nodes) / len(observed), 4) if observed else None,
        "controls_with_ax_errors": ax_errors,
        # a resumed context appears twice; its candidate counts come from the latest run
        "candidates": sum(c["candidates"] for c in {c["name"]: c for c in crawler_meta["contexts"]}.values()),
        "unexplored_candidates": sum(c["unexplored"] for c in {c["name"]: c for c in crawler_meta["contexts"]}.values()),
        "probes": sum(c["probes"] for c in crawler_meta["contexts"]),
        "resets": sum(c["restore_reset"] for c in crawler_meta["contexts"]),
        "crawl_errors": sum(len(c["errors"]) for c in crawler_meta["contexts"]),
        "failed_contexts": sum("fatal" in c for c in crawler_meta["contexts"]),
    }


def write_topology(out: Path, ung: dict, pub: dict, meta: dict, observed: dict, cfg: dict | None = None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    if cfg is not None:  # context names, descriptions and setup steps, for the executor and stability
        (out / "contexts.json").write_text(json.dumps(
            [{"name": c["name"], "description": c.get("description", c["name"]), "steps": c["steps"]}
             for c in cfg["contexts"]], indent=1, ensure_ascii=False))
    for name, obj in (("ung", ung), ("forest", pub["forest"]), ("id_map", pub["id_map"]),
                      ("entry_refs", pub["entry_refs"]), ("observed", observed), ("crawl_meta", meta)):
        (out / f"{name}.json").write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    (out / "core.txt").write_text(pub["core_text"])
    (out / "full.txt").write_text(pub["full_text"])


def crawl_app(app_key: str, budget: float | None, out_root: Path, log=print, resume: bool = False) -> dict:
    """Crawl every context. With `resume`, start from the stored crawl (graph, observed and blocked
    controls) and skip the top-level candidates its probe log already covers; the new context stats
    are appended to the old ones and the crawl times add up."""
    cfg = load_config(app_key)
    d = out_root / app_key / cfg["version"]
    old = None
    if resume:
        old = json.loads((d / "crawl_meta.json").read_text())
        done = {c["name"]: Counter((p["name"], p["role"]) for p in c.get("probe_log", []) if p["depth"] == 1)
                for c in old["contexts"]}
    app = App(cfg["bundle"])
    fixture = env.FIXTURES / f"crawl_{app_key}{env.DOC_EXT.get(cfg['bundle'], '')}"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    total = budget or cfg.get("budget_s")  # None: every context runs until no candidate is left
    ccfg = crawl_config(cfg, total / len(cfg["contexts"]) if total else None)
    t0 = time.time()
    crawler = None
    for ctx in cfg["contexts"]:
        def reset(steps=ctx["steps"]):
            env.fresh(app, cfg.get("fixture"), fixture, steps, diag_dir=ROOT_DIR / "results" / "logs" / f"crawl_diag_{app_key}")

        def reselect(steps=ctx["steps"]):
            for s in steps:
                env.apply_step(app, s)
        if crawler is None:
            crawler = Crawler(app, ccfg, reset, log)
            if old is not None:
                crawler.ung = json.loads((d / ("ung_raw.json" if (d / "ung_raw.json").exists() else "ung.json")).read_text())
                crawler.observed = json.loads((d / "observed.json").read_text())
                crawler.blocked = dict(old["blocked"])
        crawler.reset, crawler.reselect = reset, reselect
        log(f"{cfg['name']}: context {ctx['name']}")
        try:
            crawler.crawl_context(ctx["name"], Counter(done.get(ctx["name"], {})) if old is not None else None)
        except Exception as e:  # a broken context is reported in crawl_meta, the others still count
            stats = crawler.meta["contexts"][-1]
            stats["fatal"] = f"{type(e).__name__}: {e}"
            log(f"  context {ctx['name']} failed after {stats['probes']} probes: {e}")
    raw = reachable(crawler.ung)
    ung, newly = apply_rules(raw, cfg)  # no-op for a crawl run entirely under the current rules
    blocked = {**crawler.blocked, **newly}
    contexts = (old["contexts"] if old else []) + [{**c, "resumed": True} if old else c for c in crawler.meta["contexts"]]
    tag_contexts(ung, contexts)
    pub = publish(ung, cfg)
    d.mkdir(parents=True, exist_ok=True)
    (d / "ung_raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False))
    meta = {"app": cfg["bundle"], "version": cfg["version"],
            "crawl_seconds": round(time.time() - t0 + (old["crawl_seconds"] if old else 0), 1),
            "budget_s": total, "contexts": contexts, "blocked": blocked,
            "config": {k: cfg[k] for k in ("threshold", "core_depth", "max_depth", "settle", "collapse")}}
    meta["metrics"] = build_metrics(raw, ung, pub, meta, crawler.observed, blocked)
    write_topology(d, ung, pub, meta, crawler.observed, cfg)
    app.quit(force=True)
    return meta


def republish(app_key: str, out_root: Path) -> dict:
    """Rebuild forest, core, text and metrics from the stored crawl with the current config (no app).
    The crawl is untouched: `raw_ung` keeps what was explored; rules only remove from it."""
    cfg = load_config(app_key)
    d = out_root / app_key / cfg["version"]
    meta = json.loads((d / "crawl_meta.json").read_text())
    raw = json.loads((d / ("ung_raw.json" if (d / "ung_raw.json").exists() else "ung.json")).read_text())
    observed = json.loads((d / "observed.json").read_text())
    ung, newly = apply_rules(raw, cfg)
    blocked = {**meta["blocked"], **newly}
    tag_contexts(ung, meta["contexts"])
    pub = publish(ung, cfg)
    meta.update(blocked=blocked, config={k: cfg[k] for k in ("threshold", "core_depth", "max_depth", "settle", "collapse")},
                republished=time.strftime("%Y-%m-%d %H:%M"))
    meta["metrics"] = build_metrics(raw, ung, pub, meta, observed, blocked)
    (d / "ung_raw.json").write_text(json.dumps(raw, indent=1, ensure_ascii=False))
    write_topology(d, ung, pub, meta, observed, cfg)
    return meta


def capture_baselines(app_key: str, out_root: Path) -> None:
    """For a crawl made before contexts recorded their start screen: set up each context once, store
    its window controls in crawl_meta (every stats entry of that context), then republish."""
    from ..ax.snapshot import snapshot
    cfg = load_config(app_key)
    app = App(cfg["bundle"])
    d = out_root / app_key / cfg["version"]
    meta = json.loads((d / "crawl_meta.json").read_text())
    fixture = env.FIXTURES / f"crawl_{app_key}{env.DOC_EXT.get(cfg['bundle'], '')}"
    for ctx in cfg["contexts"]:
        env.fresh(app, cfg.get("fixture"), fixture, ctx["steps"])
        base = sorted(c.uid for c in snapshot(app.element()) if c.surface == "window" and c.focused_window)
        for c in meta["contexts"]:
            if c["name"] == ctx["name"]:
                c["baseline"] = base
        print(f"{app_key} {ctx['name']}: {len(base)} start-screen controls")
    app.quit(force=True)
    (d / "crawl_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    republish(app_key, out_root)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", choices=["pages", "numbers", "keynote", "calculator"])
    ap.add_argument("--budget", type=float, help="total crawl seconds (default: no cap)")
    ap.add_argument("--out", default=str(ROOT_DIR / "topologies"))
    ap.add_argument("--republish", action="store_true", help="re-apply the config to the stored crawl (no app)")
    ap.add_argument("--resume", action="store_true", help="continue the stored crawl, skipping probed candidates")
    ap.add_argument("--baselines", action="store_true", help="record each context's start screen, then republish")
    a = ap.parse_args()
    if a.baselines:
        require_trusted()
        capture_baselines(a.app, Path(a.out))
        return
    if a.republish:
        meta = republish(a.app, Path(a.out))
        print(json.dumps({"crawl_seconds": meta["crawl_seconds"], **meta["metrics"]}, indent=1))
        return
    require_trusted()
    meta = crawl_app(a.app, a.budget, Path(a.out), resume=a.resume)
    print(json.dumps({"crawl_seconds": meta["crawl_seconds"], **meta["metrics"]}, indent=1))


if __name__ == "__main__":
    main()
