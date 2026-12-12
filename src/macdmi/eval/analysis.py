"""Every report table and figure, computed from logged data only (never typed by hand).

    python -m macdmi.eval.analysis main1 [more sweeps...] [--out results/report]

Inputs: results/<sweep>/{runs,calls,actions}.jsonl and failure_labels.csv, topologies/<app>/<version>/crawl_meta.json,
stability/<app>/<cond>/result.json, docs/results/manual_effort.csv.
Outputs: report.md (T1-T7, S1, E1, D1) and F1_success.png, F2_core_steps.png, F3_failures.png;
with --paper DIR also the paper's figures, tables and number macros (paper_outputs.py).
Definitions follow the paper (§5.3): SR over all runs; Steps, Time, tokens and $ over successful runs;
core steps = steps - 3; normalized core steps over the tasks every compared interface solved.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from ..model.build import load_config
from .tasks import load_tasks

ROOT_DIR = Path(__file__).resolve().parents[3]
SETTING_NAMES = {"s1": "GUI-only", "s2": "GUI-only + Nav.forest", "s3": "GUI+DMI", "s4": "GUI+DMI (retrieved)"}
SETTINGS = tuple(SETTING_NAMES)
DMI = ("s3", "s4")  # settings with visit (S4: retrieved forest slice instead of the core topology; our extension)
KNOWLEDGE = {"s1": "/", "s2": "Nav.forest", "s3": "Nav.forest", "s4": "Retrieved forest"}
RETRIEVED = "user:Controls retrieved from the navigation forest"
MODEL_NAMES = {"terra": "GPT-6.1 Terra (medium)", "terra_none": "GPT-6.1 Terra (none)", "luna": "GPT-6 Luna (medium)"}
# validated categorical slots 1-4 of the dataviz reference palette (adjacent-pair CVD-safe in light mode; bars
# carry value labels and a legend, which the slot 2-4 contrast warning requires)
COLORS = {"s1": "#257de0", "s2": "#f47230", "s3": "#00b894", "s4": "#f2a600"}
INK, INK2, GRID = "#1f1f1f", "#5c5c5c", "#e4e4e4"
APPS = ("pages", "numbers", "keynote")
CRAWL_APPS = APPS + ("calculator",)  # Calculator: crawled for RQ1 only, no tasks
GUI_FUNCS = {"click_input", "click_on_coordinates", "drag_on_coordinates", "set_edit_text", "keyboard_input",
             "type_text", "wheel_mouse_input"}


def jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def mean(xs) -> float | None:
    xs = [x for x in xs if x is not None]
    return float(st.mean(xs)) if xs else None


def sd(xs) -> float | None:
    xs = [x for x in xs if x is not None]
    return st.stdev(xs) if len(xs) > 1 else None


def fmt(x, nd=2, pct=False) -> str:
    if x is None:
        return "–"
    return f"{100 * x:.1f}%" if pct else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


class Data:
    def __init__(self, sweeps: list[str], topo_root: Path):
        self.runs, self.calls, self.actions, self.labels, self.set_aside = [], [], [], [], []
        self.dropped = {t["id"]: t["dropped"] for t in load_tasks()[1] if t.get("dropped")}  # tasks taken out
        for s in sweeps:
            d = ROOT_DIR / "results" / s
            runs = [r for r in jsonl(d / "runs.jsonl") if not r.get("excluded")]
            self.set_aside += [r for r in jsonl(d / "runs.jsonl") if r.get("excluded")]  # interrupted attempts, re-run
            keep = {r["run_id"] for r in runs if r["task"] not in self.dropped}
            self.runs += [r for r in runs if r["run_id"] in keep]
            self.calls += [c for c in jsonl(d / "calls.jsonl") if c["run_id"] in keep]
            self.actions += [a for a in jsonl(d / "actions.jsonl") if a["run_id"] in keep]
            if (d / "failure_labels.csv").exists():
                self.labels += [x for x in csv.DictReader((d / "failure_labels.csv").open()) if x["run_id"] in keep]
        self.topo_root = topo_root
        self.groups = defaultdict(list)  # (model_key, setting) -> runs
        for r in self.runs:
            self.groups[(r["model_key"], r["setting"])].append(r)

    def configs(self):
        order = {"terra": 0, "terra_none": 1, "luna": 2}
        return sorted(self.groups, key=lambda k: (order.get(k[0], 9), k[1]))


# ---- RQ1 -----------------------------------------------------------------------------------------
def t1_build(d: Data) -> str:
    effort = {}
    path = ROOT_DIR / "docs" / "results" / "manual_effort.csv"
    if path.exists():
        for row in csv.DictReader(path.open()):
            effort[row["app"].lower()] = effort.get(row["app"].lower(), 0.0) + float(row["minutes"]) / 60
    rows = []
    for app, label, p in _variants(d):
        if not p.exists():
            rows.append([label, *["not crawled"] + ["–"] * 14])
            continue
        m = json.loads(p.read_text())
        x = m["metrics"]
        rows.append([label, x["ung_nodes"], x["ung_edges"], x["merge_nodes"], x["back_edges_removed"], x["forest_nodes"],
                     x["clones"], x["shared_subtrees"], x["core_nodes"], x["core_tokens"], x["tokens_per_control"],
                     f"{m['crawl_seconds'] / 60:.1f}", len(m["contexts"]), fmt(x["coverage"], pct=True),
                     config_items(app), f"{effort[app]:.1f}" if app in effort else "not timed"])
    return table(["App", "UNG nodes", "UNG edges", "Merge nodes", "Back edges removed", "Forest nodes", "Clones",
                  "Shared subtrees", "Core nodes", "Core tokens", "Tokens/control", "Crawl min", "Contexts",
                  "Coverage", "Config items", "Manual h"], rows)


def config_items(app: str) -> str:
    """Hand-written crawl configuration (RQ1 manual effort, countable): the app's contexts, their setup
    steps and collapse entries, plus the shared blocklist/excluded-submenu/leaf-window/gallery rules."""
    cfg = load_config(app)
    own = len(cfg["contexts"]) + sum(len(c["steps"]) for c in cfg["contexts"]) + len(cfg.get("collapse", []))
    shared = sum(len(cfg.get(k, [])) for k in ("blocklist", "excluded_submenus", "leaf_windows", "galleries", "inserters"))
    return f"{own} + {shared} shared"


def _variants(d) -> list[tuple[str, str, Path]]:
    """(app, label, crawl_meta path): the published topology, plus the pre-rule one where kept."""
    out = []
    for app in CRAWL_APPS:
        v = load_config(app)["version"]
        out.append((app, app, d.topo_root / app / v / "crawl_meta.json"))
        if (d.topo_root / app / f"{v}_unfiltered").exists():
            out.append((app, f"{app} (unfiltered)", d.topo_root / app / f"{v}_unfiltered" / "crawl_meta.json"))
    return out


def t1_contexts(d) -> str:
    """Per crawl context: effort and how probes were restored (RQ1 build cost)."""
    rows = []
    for app in CRAWL_APPS:
        p = d.topo_root / app / load_config(app)["version"] / "crawl_meta.json"
        if not p.exists():
            continue
        for c in json.loads(p.read_text())["contexts"]:
            rows.append([app, c["name"] + (" (resumed)" if c.get("resumed") else ""),
                         f"{c.get('seconds', 0) / 60:.1f}", c["probes"], c.get("reveals", "–"), c.get("candidates", "–"),
                         c.get("unexplored", "–"), *[c.get(k, "–") for k in ("restore_escape", "restore_close",
                         "restore_undo", "restore_reselect", "restore_cmdz", "restore_reset")],
                         len(c.get("errors", [])), "yes" if "fatal" in c else ""])
    return table(["App", "Context", "Minutes", "Probes", "Reveals", "Candidates", "Unexplored", "Escape", "Close",
                  "Undo", "Reselect", "Cmd+Z", "Relaunch", "Errors", "Fatal"], rows)


def t1_crawl_detail(d: Data) -> str:
    rows = []
    for app, label, p in _variants(d):
        if p.exists():
            m = json.loads(p.read_text())
            x = m["metrics"]
            rows.append([label, x["observed_controls"], x["blocked_controls"], x["candidates"], x["unexplored_candidates"],
                         x["resets"], x["controls_with_ax_errors"], x["unreachable_dropped"]])
    return table(["App", "Controls observed", "Blocked", "Click candidates", "Unexplored (budget)", "Full resets",
                  "Controls with AX errors", "Unreachable dropped"], rows)


def t2_stability(d: Data) -> str:
    rows = []
    for p in sorted((ROOT_DIR / "stability").glob("*/*/result.json")):
        r = json.loads(p.read_text())
        rows.append([r["app"], r["condition"], fmt(r["ids_unchanged"], pct=True), r["added"], r["removed"],
                     f"{r['replay_ok']}/{r['replay_n']}", fmt(r["replay_ok"] / r["replay_n"] if r["replay_n"] else None, pct=True)])
    return table(["App", "Condition", "IDs unchanged", "Nodes added", "Nodes removed", "Replay reached", "Replay rate"],
                 rows) if rows else "_No stability experiment results yet (`python -m macdmi.model.stability`)._"


# ---- RQ2 -----------------------------------------------------------------------------------------
def summary(runs: list[dict]) -> dict:
    ok = [r for r in runs if r.get("success")]
    tok = lambda r: (r.get("prompt_tokens") or 0) + (r.get("completion_tokens") or 0)
    return {"n": len(runs), "succ": len(ok), "sr": len(ok) / len(runs) if runs else None,
            "steps": mean([r.get("steps") for r in ok]), "steps_sd": sd([r.get("steps") for r in ok]),
            "time": mean([r.get("agent_seconds") for r in ok]), "tokens": mean([tok(r) for r in ok]),
            "cost": mean([r.get("cost") for r in ok]), "cost_all": mean([r.get("cost") for r in runs]),
            "harness_errors": sum(1 for r in runs if r.get("end_status") == "HARNESS_ERROR")}


def t3_main(d: Data) -> str:
    rows = []
    for mk, s in d.configs():
        x = summary(d.groups[(mk, s)])
        rows.append([SETTING_NAMES["s1" if s == "s2" else s], KNOWLEDGE[s], MODEL_NAMES.get(mk, mk),
                     f"{fmt(x['sr'], pct=True)} ({x['succ']}/{x['n']})", fmt(x["steps"]), fmt(x["time"], 1),
                     fmt(x["tokens"], 0), fmt(x["cost"], 4), fmt(x["cost_all"], 4), x["harness_errors"]])
    return table(["Interface", "Knowledge", "Model", "SR", "Steps", "Time (s)", "Tokens/task", "$/task (succ.)",
                  "$/run (all)", "Harness errors"], rows)


def normalized_core_steps(d: Data) -> dict:
    """model -> setting -> mean core steps over the tasks every setting of that model solved."""
    out = {}
    for mk in sorted({k[0] for k in d.groups}):
        settings = sorted(s for m, s in d.groups if m == mk)
        solved = [{r["task"] for r in d.groups[(mk, s)] if r.get("success")} for s in settings]
        common = set.intersection(*solved) if solved else set()
        out[mk] = {"tasks": sorted(common)}
        for s in settings:
            per_task = [mean([r["core_steps"] for r in d.groups[(mk, s)] if r["task"] == t and r.get("success")])
                        for t in common]
            out[mk][s] = mean(per_task)
    return out


def s1_one_shot(d: Data) -> str:
    rows = []
    for mk, s in d.configs():
        if s not in DMI:
            continue
        ok = [r for r in d.groups[(mk, s)] if r.get("success")]
        one = sum(1 for r in ok if r.get("steps") == 4)
        rows.append([MODEL_NAMES.get(mk, mk), SETTING_NAMES[s], f"{one}/{len(ok)}", fmt(one / len(ok) if ok else None, pct=True)])
    return table(["Model", "Interface", "Successful runs in 4 calls", "Share"], rows)


def t4_overhead(d: Data) -> str:
    by = defaultdict(list)
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    for c in d.calls:
        if c.get("agent") == "app" and c["run_id"] in run_cfg:
            by[run_cfg[c["run_id"]]].append(c)
    rows, prompt_mean = [], {}
    for key in d.configs():
        cs = by.get(key, [])
        if not cs:
            continue
        sec = lambda name: mean([c["sections"].get(name, 0) for c in cs])
        pm = mean([c.get("prompt_tokens") for c in cs])
        prompt_mean[key] = pm
        rows.append([MODEL_NAMES.get(key[0], key[0]), SETTING_NAMES[key[1]], len(cs), fmt(pm, 0), fmt(sec("system"), 0),
                     fmt(sec("topology") + sec(RETRIEVED), 0), fmt(sec("user:Control items on the current screen"), 0),
                     fmt(mean([c.get("image_tokens_est") for c in cs]), 0), fmt(sec("user:Step history"), 0),
                     fmt(sec("user:Texts of data items (passive get_texts)"), 0),
                     fmt(mean([(c.get("cached_tokens") or 0) / c["prompt_tokens"] for c in cs if c.get("prompt_tokens")]), pct=True),
                     fmt(mean([c.get("latency_s") for c in cs]), 1)])
    share = []
    for mk, s in sorted(k for k in prompt_mean if k[1] in DMI):
        if (mk, "s1") in prompt_mean:
            extra = prompt_mean[(mk, s)] - prompt_mean[(mk, "s1")]
            topo = mean([c["sections"].get("topology", 0) + c["sections"].get(RETRIEVED, 0) for c in by[(mk, s)]])
            share.append(f"- {MODEL_NAMES.get(mk, mk)}: {SETTING_NAMES[s]} adds {extra:.0f} prompt tokens per AppAgent call over "
                         f"GUI-only; {fmt(topo / extra if extra else None, pct=True)} of that is the navigation topology.")
    return table(["Model", "Interface", "AppAgent calls", "Prompt tok/call", "Instructions", "Topology (S4: retrieved)", "Control list",
                  "Screenshot (est.)", "History", "Passive texts", "Cache hit", "Latency/call (s)"], rows) + \
        ("\n\n" + "\n".join(share) if share else "")


def t6_executor(d: Data) -> str:
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    visits = [a for a in d.actions if a.get("function") == "visit"]
    cmds = [c for a in visits for c in (a.get("result") or {}).get("results", [])]
    codes = Counter((c.get("error") or {}).get("code") for c in cmds if not c.get("ok"))
    parse = Counter((a.get("result") or {}).get("error", {}).get("code") for a in visits
                    if (a.get("result") or {}).get("error"))
    dmi = [a for a in d.actions if run_cfg.get(a["run_id"], ("", ""))[1] in DMI and a.get("function")]
    gui = sum(1 for a in dmi if a["function"] in GUI_FUNCS)
    ifaces = Counter((a["function"], "ok" if a.get("ok") else (a.get("error") or {}).get("code"))
                     for a in dmi if a["function"] not in GUI_FUNCS | {"visit", "further_query", "search_controls"})
    lines = [table(["visit calls", "commands executed", "commands ok", "retries (mean)", "fuzzy rescues", "surfaces closed",
                    "path length (mean)", "seconds/command (mean)"],
                   [[len(visits), len(cmds), sum(1 for c in cmds if c.get("ok")), fmt(mean([c.get("retries") for c in cmds])),
                     sum(c.get("fuzzy", 0) for c in cmds), sum(c.get("closed", 0) for c in cmds),
                     fmt(mean([len(c.get("path", [])) for c in cmds])), fmt(mean([c.get("seconds") for c in cmds]))]]),
             "", "Command failures by code: " + (", ".join(f"{k}: {v}" for k, v in codes.most_common()) or "none"),
             "Rejected visit calls: " + (", ".join(f"{k}: {v}" for k, v in parse.most_common()) or "none"),
             f"GUI (slow-path) actions in GUI+DMI runs (S3 and S4): {gui} of {len(dmi)} ({fmt(gui / len(dmi) if dmi else None, pct=True)})",
             "State/observation interface calls: " + (", ".join(f"{f} {o}: {n}" for (f, o), n in ifaces.most_common()) or "none")]
    used = {a["run_id"] for a in visits}
    searched = {a["run_id"] for a in d.actions if a.get("function") == "search_controls"}
    for mk, s in sorted({v for v in run_cfg.values() if v[1] in DMI}):
        rs = [r for r, v in run_cfg.items() if v == (mk, s)]
        n = sum(r in used for r in rs)
        lines.append(f"{SETTING_NAMES[s]} runs that called `visit` ({MODEL_NAMES.get(mk, mk)}): {n} of {len(rs)} "
                     f"({fmt(n / len(rs) if rs else None, pct=True)})"
                     + (f"; called `search_controls`: {sum(r in searched for r in rs)}" if s == "s4" else ""))
    return "\n".join(lines)


def t7_per_task(d: Data) -> str:
    keys = d.configs()
    tasks = sorted({r["task"] for r in d.runs}, key=lambda t: (t.split("_")[0], t))
    rows = []
    for t in tasks:
        row = [t, next((r["tier"] for r in d.runs if r["task"] == t), "")]
        for k in keys:
            rs = [r for r in d.groups[k] if r["task"] == t]
            ok = [r for r in rs if r.get("success")]
            row.append(f"{len(ok)}/{len(rs)}" + (f" ({fmt(mean([r['steps'] for r in ok]), 1)})" if ok else "") if rs else "–")
        rows.append(row)
    return table(["Task", "Tier", *[f"{MODEL_NAMES.get(m, m)} {SETTING_NAMES[s]}" for m, s in keys]], rows)


# ---- RQ3 -----------------------------------------------------------------------------------------
def failure_rows(d: Data, harness: bool = False) -> list[dict]:
    """Final label per failed run (the reviewer's where given, else the judge's). Harness rows (excluded,
    re-run attempts) are not agent failures and are left out unless `harness`. A label counts as confirmed
    when a reviewer filled it in and did not mark it pending."""
    out = []
    for row in d.labels:
        final_cat = row.get("human_category") or row.get("judge_category")
        final_sub = row.get("human_subcategory") or row.get("judge_subcategory")
        if (final_cat == "harness") != harness:
            continue
        out.append({**row, "category": final_cat, "subcategory": final_sub,
                    "confirmed": bool(row.get("human_category")) and "pending" not in (row.get("labeller") or "")})
    return out


def t5_failures(d: Data) -> str:
    rows_ = failure_rows(d)
    if not rows_:
        return "_No failure labels yet (`python -m macdmi.eval.failures <sweep>`)._"
    rows = []
    for s in SETTINGS:
        rs = [r for r in rows_ if r["setting"] == s]
        if not rs:
            continue
        cats = Counter(r["category"] for r in rs)
        subs = Counter((r["category"], r["subcategory"]) for r in rs)
        for (cat, sub), n in subs.most_common():
            rows.append([SETTING_NAMES[s], cat, sub, n, fmt(n / len(rs), pct=True), f"{cats[cat]}/{len(rs)}",
                         ", ".join(r["run_id"] for r in rs if r["subcategory"] == sub)[:120]])
    unconf = sum(1 for r in rows_ if not r["confirmed"])
    harness = failure_rows(d, harness=True)
    return table(["Interface", "Category", "Subcategory", "Failures", "Share", "Category total", "Example runs"], rows) + \
        (f"\n\n**{unconf} of {len(rows_)} labels are not yet confirmed by a person** (judge proposal, or reviewed by "
         "an AI assistant with human confirmation pending; see `labeller` in failure_labels.csv)." if unconf else "") + \
        (f"\n\nNot agent failures (excluded attempts that were re-run): {len(harness)} "
         f"({', '.join(sorted(r['run_id'] for r in harness))})." if harness else "")


# ---- examples & mapping ----------------------------------------------------------------------------
def e1_example(d: Data) -> str:
    """One task as a GUI-only run next to a GUI+DMI run that used `visit` (same model), choosing the pair with the
    largest step saving (ties: task name); falls back to any pair solved by both."""
    visits = {a["run_id"] for a in d.actions if a.get("function") == "visit" and a.get("ok")}
    pairs = []
    for t in sorted({r["task"] for r in d.runs}):
        for mk in sorted({r["model_key"] for r in d.runs}):
            ok = lambda s, need=False: [r for r in d.runs if r["task"] == t and r["model_key"] == mk and r["setting"] == s
                                        and r.get("success") and (not need or r["run_id"] in visits)]
            s1, s3 = ok("s1"), ok("s3", True) or ok("s3")
            if s1 and s3:
                a1, a3 = min(s1, key=lambda r: r["run_id"]), min(s3, key=lambda r: (r["steps"], r["run_id"]))
                pairs.append((a3["run_id"] not in visits, a3["steps"] - a1["steps"], t, a1, a3))
    if pairs:
        _, _, t, a1, a3 = min(pairs, key=lambda x: x[:3])
        pair = {"s1": a1, "s3": a3}
        lines = [f"Task `{t}` ({MODEL_NAMES.get(a1['model_key'], a1['model_key'])}; runs `{a1['run_id']}`, `{a3['run_id']}`)"]
        for s, r in pair.items():
            acts = [a for a in d.actions if a["run_id"] == r["run_id"] and a.get("function")]
            desc = []
            for a in acts:
                if a["function"] == "visit":
                    desc.append("visit(" + json.dumps(a.get("args", {}).get("target_funcs"), ensure_ascii=False) + ")")
                else:
                    desc.append(f"{a['function']}({a.get('label', '')}{', ' + json.dumps(a.get('args'), ensure_ascii=False) if a.get('args') else ''})")
            lines.append(f"- **{SETTING_NAMES[s]}** ({r['steps']} LLM calls): " + " → ".join(desc))
        return "\n".join(lines)
    return "_No task solved by both GUI-only and GUI+DMI yet._"


def d1_mapping(d: Data) -> str:
    from ..runtime import interfaces
    doc = interfaces.__doc__.split("\n\n", 2)[-1].strip()
    used = Counter((a["function"], "ok" if a.get("ok") else (a.get("error") or {}).get("code"))
                   for a in d.actions if a.get("function") in interfaces.INTERFACES)
    return doc + "\n\nObserved outcomes: " + (", ".join(f"{f} {o}: {n}" for (f, o), n in used.most_common()) or "none yet")


# ---- figures ---------------------------------------------------------------------------------------
def _axes(ax, ylabel: str):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel, color=INK2)


def _grouped(path: Path, title: str, ylabel: str, data: dict, value_fmt):
    """data: model_key -> setting -> value (None skipped)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    models = list(data)
    settings = [s for s in SETTINGS if any(data[m].get(s) is not None for m in models)]
    if not models or not settings:
        return
    fig, ax = plt.subplots(figsize=(1.9 * len(models) + 2.4, 3.6), dpi=200)
    width = 0.8 / len(settings)
    for i, s in enumerate(settings):
        xs = [j + (i - (len(settings) - 1) / 2) * width for j in range(len(models))]
        vals = [data[m].get(s) for m in models]
        for x, v in zip(xs, vals):
            if v is None:
                continue
            ax.bar(x, v, width * 0.92, color=COLORS[s], label=SETTING_NAMES[s] if x == xs[0] or vals[0] is None else None)
            ax.text(x, v, value_fmt(v), ha="center", va="bottom", fontsize=7, color=INK)
    ax.set_xticks(range(len(models)), [MODEL_NAMES.get(m, m) for m in models], fontsize=8, color=INK)
    _axes(ax, ylabel)
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    handles, labels = ax.get_legend_handles_labels()
    uniq = dict(zip(labels, handles))
    ax.legend(uniq.values(), uniq.keys(), frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(1, 1))
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def f1_success(d: Data, out: Path):
    data = defaultdict(dict)
    for mk, s in d.configs():
        data[mk][s] = summary(d.groups[(mk, s)])["sr"]
    _grouped(out / "F1_success.png", "Success rate by interface and model", "Success rate (%)",
             {m: {s: (v * 100 if v is not None else None) for s, v in ss.items()} for m, ss in data.items()},
             lambda v: f"{v:.0f}%")


def f2_core_steps(d: Data, out: Path):
    ncs = normalized_core_steps(d)
    _grouped(out / "F2_core_steps.png", "Normalized core steps (tasks solved by every interface)", "Core LLM calls",
             {m: {s: v for s, v in x.items() if s in SETTINGS} for m, x in ncs.items()}, lambda v: f"{v:.2f}")


def f3_failures(d: Data, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows_ = failure_rows(d)
    settings = [s for s in ("s4", "s3", "s1") if any(r["setting"] == s for r in rows_)]
    if not settings:
        return
    fig, ax = plt.subplots(figsize=(6.4, 1.2 + 0.5 * len(settings)), dpi=200)
    for i, s in enumerate(settings):
        rs = [r for r in rows_ if r["setting"] == s]
        n_pol = sum(1 for r in rs if r["category"] == "policy")
        pol = n_pol / len(rs)
        ax.barh(i, pol, 0.6, color=COLORS["s1"], label="Policy-level" if i == 0 else None)
        ax.barh(i, 1 - pol, 0.6, left=pol, color=COLORS["s2"], label="Mechanism-level" if i == 0 else None)
        if pol >= 0.12:  # label a segment only when it is wide enough to hold the text
            ax.text(pol / 2, i, f"{pol:.0%} ({n_pol}/{len(rs)})", ha="center", va="center", fontsize=7, color="white")
        if 1 - pol >= 0.12:
            ax.text(pol + (1 - pol) / 2, i, f"{1 - pol:.0%} ({len(rs) - n_pol}/{len(rs)})", ha="center", va="center",
                    fontsize=7, color=INK)
    ax.set_yticks(range(len(settings)), [SETTING_NAMES[s] for s in settings], fontsize=8, color=INK)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=INK2, length=0)
    ax.set_title("Failure causes (paper Fig. 6)", loc="left", fontsize=10, color=INK)
    ax.legend(frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(1, 1))
    fig.tight_layout()
    fig.savefig(out / "F3_failures.png", facecolor="white")
    plt.close(fig)


def report(sweeps: list[str], out: Path, topo_root: Path) -> Path:
    d = Data(sweeps, topo_root)
    out.mkdir(parents=True, exist_ok=True)
    f1_success(d, out)
    f2_core_steps(d, out)
    f3_failures(d, out)
    ncs = normalized_core_steps(d)
    shown = ["s1", "s2", "s3"] + (["s4"] if any("s4" in x for x in ncs.values()) else [])
    ncs_rows = [[MODEL_NAMES.get(m, m), len(x["tasks"]), *[fmt(x.get(s)) for s in shown]] for m, x in ncs.items()]
    dropped = "".join(f"\n- Task `{t}` dropped from the analysis: {why}" for t, why in d.dropped.items())
    md = f"""# MacDMI results (sweeps: {', '.join(sweeps)}; {len(d.runs)} runs)
{dropped}

## RQ1 · T1 Build cost and size
{t1_build(d)}

{t1_crawl_detail(d)}

{t1_contexts(d)}

## RQ1 · T2 Stability
{t2_stability(d)}

## RQ2 · T3 Results across interfaces and models (paper Table 3)
SR over all runs; Steps, Time, Tokens and $/task over successful runs only.

{t3_main(d)}

## RQ2 · F2 Normalized core steps (paper Fig. 5b)
Core steps = LLM calls − 3; averaged per task, then over the tasks solved by every interface of that model.

{table(["Model", "Common tasks", *[SETTING_NAMES[s] for s in shown]], ncs_rows)}

![F1](F1_success.png) ![F2](F2_core_steps.png)

## RQ2 · S1 One-shot completion (paper §5.3)
{s1_one_shot(d)}

## RQ2 · T4 Token and latency overhead (paper §5.4)
Per AppAgent call; text sections counted with o200k_base, screenshot = API prompt tokens − text sections.

{t4_overhead(d)}

## RQ3 · T5 Failure causes (paper §5.6, Fig. 6)
{t5_failures(d)}

![F3](F3_failures.png)

## RQ3 · T6 Executor reliability
{t6_executor(d)}

## T7 Per-task results (successes/runs, mean steps of successful runs)
{t7_per_task(d)}

## E1 Example trajectory (paper Table 1)
{e1_example(d)}

## D1 State and observation interfaces on macOS AX (paper Table 2)
{d1_mapping(d)}
"""
    (out / "report.md").write_text(md)
    return out / "report.md"


def crawl_report(topo_root: Path) -> str:
    """RQ1 build tables alone (no sweep needed)."""
    d = argparse.Namespace(topo_root=topo_root)
    return (f"# Crawl summary\n\nGenerated by `python -m macdmi.eval.analysis --crawl-only` from "
            f"`topologies/<app>/<version>*/crawl_meta.json` and `docs/results/manual_effort.csv`. \"(unfiltered)\" rows are "
            f"the crawl before the 2026-12-01 rule exclusions.\n\n## T1. Build\n\n{t1_build(d)}\n\n"
            f"## T1b. Crawl detail\n\n{t1_crawl_detail(d)}\n\n## T1c. Per context\n\n{t1_contexts(d)}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweeps", nargs="*")
    ap.add_argument("--crawl-only", action="store_true", help="write docs/results/crawl_summary.md and stop")
    ap.add_argument("--out", default=None)
    ap.add_argument("--topologies", default=str(ROOT_DIR / "topologies"))
    ap.add_argument("--paper", default=None, help="also write paper figures, LaTeX tables and number macros here")
    ap.add_argument("--paper-tag", default="", help="batch tag for the paper outputs (file suffix, macro prefix)")
    a = ap.parse_args()
    if a.crawl_only:
        text = crawl_report(Path(a.topologies))
        (ROOT_DIR / "docs" / "results" / "crawl_summary.md").write_text(text)
        print(text)
        return
    out = Path(a.out) if a.out else ROOT_DIR / "results" / ("report_" + "_".join(a.sweeps))
    print(report(a.sweeps, out, Path(a.topologies)))
    if a.paper:
        from .paper_outputs import write
        print(write(Data(a.sweeps, Path(a.topologies)), Path(a.paper), a.paper_tag))


if __name__ == "__main__":
    main()
