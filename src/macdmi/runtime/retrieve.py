"""Embedding retrieval over the navigation forest, for the S4 setting (GUI+DMI with a retrieved slice of the
forest instead of the whole core topology). This is our extension, not part of the paper: DMI puts the
pruned core topology in every AppAgent prompt (§3.3, "Query on demand").

Each functional control of the full forest (a leaf, or a toggle: what `visit` executes) is one document:
its name, type, description and the names along its navigation path (the paper's §3.3 argument against a
flat list: generic names such as "OK" are only told apart by their path). Ranking is hybrid by default:
cosine similarity of the embeddings fused with BM25 over the same documents by reciprocal rank fusion,
because control documents are a few words long and an exact word ("Duplicate") must not lose to a common one
("slide"). Hits are rendered with the ids of their path nodes, so the agent can `visit` them,
`further_query` a path node, and pass `entry_ref_id` for shared subtrees.
Vectors are cached per app/version/model in .cache/embeddings/ (gitignored, rebuilt when the documents change).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np

from .commands import TOGGLE_TYPES

OPENROUTER = "https://openrouter.ai/api/v1"
EMBED_MODEL = "openai/text-embedding-3-small"
EMBED_PRICE = 0.02 / 1e6  # $ per input token on OpenRouter, 2026-12-02 (fallback when no cost is reported)
CACHE_DIR = Path(__file__).resolve().parents[3] / ".cache" / "embeddings"
DESC_CHARS = 80
CLAUSE_SPLIT = re.compile(r"[,;]|\b(?:and|then|also)\b", re.I)
RRF_K = 60  # reciprocal rank fusion constant (Cormack et al., 2009)
STOP = frozenset("a an the to of in on and or for with this that is are be it its as by at from all every into your "
                 "you my me make set change please can i want would like".split())


def words(text: str) -> list[str]:
    """Lowercase words, camel case split, light suffix stemming, stop words dropped (BM25 side)."""
    text = re.sub(r"_NS:\d+", " ", re.sub(r"([a-z])([A-Z])", r"\1 \2", text or ""))
    out = []
    for w in re.findall(r"[a-z]+|\d+", text.lower()):
        if w in STOP:
            continue
        for suf in ("ing", "ed", "es", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def clauses(query: str) -> list[str]:
    """The clauses of a multi-intent request, split at commas, semicolons and "and"/"then"/"also";
    fragments without a content word are dropped."""
    return [p.strip() for p in CLAUSE_SPLIT.split(query) if words(p)]


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.tf = [Counter(d) for d in docs]
        self.len = np.array([len(d) for d in docs], dtype=np.float32)
        df = Counter(w for t in self.tf for w in t)
        self.idf = {w: math.log(1 + (len(docs) - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self.k1, self.b, self.avg = k1, b, float(self.len.mean())

    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.tf), dtype=np.float32)
        for w in set(words(query)) & self.idf.keys():
            for i, t in enumerate(self.tf):
                if w in t:
                    out[i] += self.idf[w] * t[w] * (self.k1 + 1) / (
                        t[w] + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


class OpenRouterEmbedder:
    """OpenRouter embeddings, provider pinned, no fallbacks; every call is charged to the sweep's Budget."""

    def __init__(self, budget, model: str = EMBED_MODEL, provider: str = "openai", api_key: str | None = None):
        import os
        from openai import OpenAI
        key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set (put it in .env)")
        self.client = OpenAI(base_url=OPENROUTER, api_key=key, max_retries=2, timeout=120)
        self.model, self.provider, self.budget = model, provider, budget

    def __call__(self, texts: list[str]) -> tuple[np.ndarray, dict]:
        self.budget.check()
        vecs, tokens, cost, t0 = [], 0, 0.0, time.time()
        for i in range(0, len(texts), 256):
            r = self.client.embeddings.create(model=self.model, input=texts[i:i + 256], extra_body={
                "provider": {"order": [self.provider], "allow_fallbacks": False}})
            vecs += [d.embedding for d in sorted(r.data, key=lambda d: d.index)]
            n = r.usage.prompt_tokens
            c = (getattr(r.usage, "model_extra", None) or {}).get("cost")
            tokens, cost = tokens + n, cost + (c if c is not None else n * EMBED_PRICE)
        self.budget.add(cost)
        return np.asarray(vecs, dtype=np.float32), {"tokens": tokens, "cost": round(cost, 8),
                                                     "latency_s": round(time.time() - t0, 3)}


class HashEmbedder:
    """Deterministic bag-of-words vectors: tests and dry runs ($0, no network)."""
    model = "hash"

    def __call__(self, texts: list[str]) -> tuple[np.ndarray, dict]:
        out = np.zeros((len(texts), 256), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z0-9]+", t.lower()):
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 256] += 1
        return out, {"tokens": 0, "cost": 0.0, "latency_s": 0.0}


class Retriever:
    def __init__(self, topo, embed, cache_dir: Path | None = CACHE_DIR, mode: str = "hybrid"):
        self.topo, self.embed, self.mode = topo, embed, mode
        nodes, edges = topo.forest["nodes"], topo.forest["edges"]
        self.uids = [u for u, n in nodes.items() if u != "root" and not n.get("is_ref") and not topo.blocked(n["name"])
                     and (not edges.get(u) or n["control_type"] in TOGGLE_TYPES)]
        docs = [self.document(u) for u in self.uids]
        self.bm25 = BM25([words(d) for d in docs])
        key = hashlib.sha256(json.dumps([embed.model, docs]).encode()).hexdigest()[:16]
        cache = None
        if cache_dir is not None and topo.dir is not None:
            slug = embed.model.replace("/", "_")
            cache = Path(cache_dir) / f"{Path(topo.dir).parent.name}-{Path(topo.dir).name}-{slug}.npz"
        if cache and cache.exists() and str(np.load(cache)["key"]) == key:
            self.vecs, self.index_info = np.load(cache)["vecs"], {"cached": True, "cost": 0.0}
        else:
            self.vecs, self.index_info = embed(docs)
            if cache:
                cache.parent.mkdir(parents=True, exist_ok=True)
                np.savez(cache, vecs=self.vecs, key=key)
        self.vecs = self.vecs / np.maximum(np.linalg.norm(self.vecs, axis=1, keepdims=True), 1e-9)
        self.key = key

    def _path(self, uid: str) -> list[str]:
        return self.topo.full_path(uid)[:-1]  # navigation nodes above the control, root excluded

    def document(self, uid: str) -> str:
        n = self.topo.forest["nodes"][uid]
        names = [self.topo.forest["nodes"][p]["name"] for p in self._path(uid)]
        desc = " ".join((n.get("description") or "").split())
        return f"{n['name']} ({n['control_type']}). {desc} Path: {' > '.join(names) or 'top level'}"

    def scores(self, query: str, vec: np.ndarray | None) -> np.ndarray:
        """Per document: cosine (dense), BM25, or the reciprocal-rank-fusion score of both rankings
        (hybrid; a document BM25 does not match gets no BM25 term)."""
        if self.mode == "bm25":
            return self.bm25.scores(query)
        dense = self.vecs @ (vec / max(float(np.linalg.norm(vec)), 1e-9))
        if self.mode == "dense":
            return dense
        lex, fused = self.bm25.scores(query), np.zeros_like(dense)
        for s, mask in ((dense, np.ones(len(dense), bool)), (lex, lex > 0)):
            rank = np.empty(len(s), dtype=np.float32)
            rank[np.argsort(-s)] = np.arange(1, len(s) + 1)
            fused += np.where(mask, 1.0 / (RRF_K + rank), 0.0)
        return fused

    def search(self, query: str, k: int) -> tuple[list[tuple[int, float]], dict]:
        """Top-k (id, score) for the query, plus the embedding call's usage. A multi-intent query ("make it
        bold, centred and 14 pt") is ranked whole and per clause, and the rankings are merged round-robin,
        so every clause gets slots instead of the most frequent intent taking all k."""
        parts = clauses(query)
        qs = [query] + parts if len(parts) > 1 else [query]
        if self.mode == "bm25":
            vecs, info = [None] * len(qs), {"tokens": 0, "cost": 0.0, "latency_s": 0.0}
        else:
            vecs, info = self.embed(qs)
        ranked = [(lambda s: [(int(i), float(s[i])) for i in np.argsort(-s)[:k]])(self.scores(q, v))
                  for q, v in zip(qs, vecs)]
        out, seen = [], set()
        for row in zip(*ranked):
            for i, sc in row:
                if i not in seen and len(out) < k:
                    seen.add(i)
                    out.append((self.topo.id_map[self.uids[i]], round(sc, 5)))
        return out, {**info, "clauses": parts if len(parts) > 1 else []}

    def render(self, node_id: int) -> str:
        """`name(type)(desc:...)_id  path: A_1 > B_2 [entry_ref_id: [..]]`"""
        nodes = self.topo.forest["nodes"]
        uid = self.topo.reverse[node_id]
        n = nodes[uid]
        desc = " ".join((n.get("description") or "").split())
        label = f"{n['name'] or '[unnamed]'}({n['control_type']})"
        if desc:
            label += f"(desc:{desc[:DESC_CHARS]}{'...' if len(desc) > DESC_CHARS else ''})"
        path = self._path(uid)
        steps = [f"{nodes[p]['name'] or '[unnamed]'}_{self.topo.id_map[p]}" for p in path if not nodes[p].get("is_ref")]
        refs = [self.topo.id_map[p] for p in path if nodes[p].get("is_ref")]
        return (f"{label}_{node_id}  path: {' > '.join(steps) or '(top level)'}"
                + (f"  [entry_ref_id: {refs}]" if refs else ""))
