"""Crawl an app and publish its topology (UNG -> forest -> core -> text) plus RQ1 build metrics.

    python -m macdmi.model.build pages [--budget 600] [--out topologies]   # no --budget: no time cap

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
        "unreachable_dropped": len(raw_ung["nodes"]) - len(ung["nodes"]),
        "forest_nodes": len(fnodes) - 1,
        "clones": sum(1 for u in fnodes if "_copy" in u),
        "shared_subtrees": sum(1 for n in fnodes.values() if n.get("subtree_root")),
        "ref_stubs": sum(1 for n in fnodes.values() if n.get("is_ref")),
        "core_nodes": core_n, "core_tokens": core_tokens, "full_tokens": count_tokens(pub["full_text"]),
        "tokens_per_control": round(core_tokens / core_n, 2) if core_n else None,
        "observed_controls": len(observed), "blocked_controls": len(blocked),
        "coverage": round(len(nodes) / len(observed), 4) if observed else None,
        "controls_with_ax_errors": ax_errors,
        "candidates": sum(c["candidates"] for c in crawler_meta["contexts"]),
        "unexplored_candidates": sum(c["unexplored"] for c in crawler_meta["contexts"]),
        "resets": sum(c["restore_reset"] for c in crawler_meta["contexts"]),
        "crawl_errors": sum(len(c["errors"]) for c in crawler_meta["contexts"]),
        "failed_contexts": sum("fatal" in c for c in crawler_meta["contexts"]),
    }


def write_topology(out: Path, ung: dict, pub: dict, meta: dict, observed: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, obj in (("ung", ung), ("forest", pub["forest"]), ("id_map", pub["id_map"]),
                      ("entry_refs", pub["entry_refs"]), ("observed", observed), ("crawl_meta", meta)):
        (out / f"{name}.json").write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    (out / "core.txt").write_text(pub["core_text"])
    (out / "full.txt").write_text(pub["full_text"])


def crawl_app(app_key: str, budget: float | None, out_root: Path, log=print) -> dict:
    cfg = load_config(app_key)
    app = App(cfg["bundle"])
    fixture = env.FIXTURES / f"crawl_{app_key}{env.DOC_EXT[cfg['bundle']]}"
    fixture.parent.mkdir(parents=True, exist_ok=True)
    total = budget or cfg.get("budget_s")  # None: every context runs until no candidate is left
    ccfg = CrawlConfig(cfg["blocklist"], cfg["excluded_submenus"], cfg.get("openers", []), cfg.get("leaf_windows", []),
                       cfg["max_depth"], cfg["settle"], total / len(cfg["contexts"]) if total else None)
    t0 = time.time()
    crawler = None
    for ctx in cfg["contexts"]:
        def reset(steps=ctx["steps"]):
            env.fresh(app, cfg["fixture"], fixture, steps, diag_dir=ROOT_DIR / "results" / "logs" / f"crawl_diag_{app_key}")

        def reselect(steps=ctx["steps"]):
            for s in steps:
                env.apply_step(app, s)
        if crawler is None:
            crawler = Crawler(app, ccfg, reset, log)
        crawler.reset, crawler.reselect = reset, reselect
        log(f"{cfg['name']}: context {ctx['name']}")
        try:
            crawler.crawl_context(ctx["name"])
        except Exception as e:  # a broken context is reported in crawl_meta, the others still count
            stats = crawler.meta["contexts"][-1]
            stats["fatal"] = f"{type(e).__name__}: {e}"
            log(f"  context {ctx['name']} failed after {stats['probes']} probes: {e}")
    ung = reachable(crawler.ung)
    pub = publish(ung, cfg)
    meta = {"app": cfg["bundle"], "version": cfg["version"], "crawl_seconds": round(time.time() - t0, 1),
            "budget_s": total, "contexts": crawler.meta["contexts"], "blocked": crawler.blocked,
            "config": {k: cfg[k] for k in ("threshold", "core_depth", "max_depth", "settle", "collapse")}}
    meta["metrics"] = build_metrics(crawler.ung, ung, pub, crawler.meta, crawler.observed, crawler.blocked)
    write_topology(out_root / app_key / cfg["version"], ung, pub, meta, crawler.observed)
    app.quit(force=True)
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app", choices=["pages", "numbers", "keynote"])
    ap.add_argument("--budget", type=float, help="total crawl seconds (default: no cap)")
    ap.add_argument("--out", default=str(ROOT_DIR / "topologies"))
    a = ap.parse_args()
    require_trusted()
    meta = crawl_app(a.app, a.budget, Path(a.out))
    print(json.dumps({"crawl_seconds": meta["crawl_seconds"], **meta["metrics"]}, indent=1))


if __name__ == "__main__":
    main()
