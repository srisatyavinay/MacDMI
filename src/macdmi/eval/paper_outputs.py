"""Paper outputs: vector figures, booktabs tables and number macros, all computed from the logged data
(the same Data and definitions as analysis.py). The LaTeX paper only \\input{}s these files, so no result
in it is typed by hand.

    python -m macdmi.eval.analysis main1 --paper paper/generated
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .analysis import (APPS, COLORS, GRID, INK, INK2, MODEL_NAMES, ROOT_DIR, SETTING_NAMES, Data, GUI_FUNCS,
                       failure_rows, mean, normalized_core_steps, summary)
from .tasks import load_tasks

SHORT = {"s1": "GUI-only", "s2": "GUI-only + forest", "s3": "GUI+DMI"}
MAC = {"s1": "Gui", "s2": "Forest", "s3": "Dmi"}
TIER = {"single-step": "single", "deep-navigation": "deep", "stateful": "stateful", "multi-step": "multi"}
# OSWorld-W task labels used in docs/TASKS_OSWORLD_W.md, keyed by the task id prefix
OSWORLD_LABEL = {"0e763496": "W3", "ecc2413d": "W9", "4188d3a4": "E2", "51b11269": "E3", "abed40dc": "E9",
                 "ecb0df7a": "E11", "9ec204e4": "P5", "ce88f674": "P7"}  # setting names in macros (no digits in TeX names)
APP_NAME = {"pages": "Pages", "numbers": "Numbers", "keynote": "Keynote", "calculator": "Calculator"}
CONDS = ("relaunch", "resize", "language")
COND_COLORS = dict(zip(CONDS, (COLORS["s1"], COLORS["s2"], COLORS["s3"])))
SECTIONS = [("Instructions", lambda c: c["sections"].get("system", 0)),
            ("Navigation forest", lambda c: c["sections"].get("topology", 0)),
            ("Control list", lambda c: c["sections"].get("user:Control items on the current screen", 0)),
            ("Screenshots (est.)", lambda c: c.get("image_tokens_est") or 0)]
SECTION_COLORS = ["#8a8a8a", COLORS["s3"], COLORS["s1"], COLORS["s2"]]


def tex(s) -> str:
    return str(s).replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&") \
        .replace("#", r"\#").replace("$", r"\$")


def macro(name: str, value) -> str:
    return f"\\newcommand{{\\{name}}}{{{value}}}"


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42, "axes.titlesize": 8.5})
    return plt


def _style(ax, ylabel: str = "", grid_axis: str = "y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK2)
    ax.tick_params(colors=INK2, length=2)
    getattr(ax, f"{grid_axis}axis").grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, color=INK)


def _app_calls(d: Data) -> dict:
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    by = defaultdict(list)
    for c in d.calls:
        if c.get("agent") == "app" and c["run_id"] in run_cfg:
            by[run_cfg[c["run_id"]]].append(c)
    return by


# ---- figures ---------------------------------------------------------------------------------------
def fig_steps_cost(d: Data, out: Path) -> None:
    """(a) normalized core steps and (b) mean cost per successful run, per model and interface."""
    plt = _plt()
    ncs = normalized_core_steps(d)
    models = [m for m in ("terra", "luna") if m in ncs]
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.3))
    panels = [("(a) Core steps per task (tasks solved by all interfaces)", "Core LLM calls",
               lambda m, s: ncs[m].get(s), "{:.2f}"),
              ("(b) Cost per successful run", "US$", lambda m, s: summary(d.groups[(m, s)])["cost"]
               if d.groups.get((m, s)) else None, "{:.3f}")]
    for ax, (title, ylabel, val, f) in zip(axes, panels):
        width = 0.26
        for i, s in enumerate(("s1", "s2", "s3")):
            for j, m in enumerate(models):
                v = val(m, s)
                if v is None:
                    continue
                x = j + (i - 1) * width
                ax.bar(x, v, width * 0.9, color=COLORS[s], label=SHORT[s] if j == 0 else None)
                ax.text(x, v, f.format(v), ha="center", va="bottom", fontsize=6.5, color=INK)
        ax.set_xticks(range(len(models)), [MODEL_NAMES[m] for m in models])
        _style(ax, ylabel)
        ax.set_title(title, loc="left", color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out / "fig_steps_cost.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_tokens(d: Data, out: Path) -> None:
    """Mean prompt tokens per AppAgent call, stacked by section, with the cache-hit share annotated."""
    plt = _plt()
    by = _app_calls(d)
    keys = [k for k in d.configs() if by.get(k)]
    fig, ax = plt.subplots(figsize=(6.8, 2.2))
    for i, k in enumerate(keys):
        left = 0
        for (name, f), col in zip(SECTIONS, SECTION_COLORS):
            v = mean([f(c) for c in by[k]])
            ax.barh(i, v, color=col, height=0.62, left=left, label=name if i == 0 else None)
            left += v
        rest = mean([c.get("prompt_tokens") or 0 for c in by[k]]) - left
        if rest > 0:
            ax.barh(i, rest, color="#d9d9d9", height=0.62, left=left, label="History and other" if i == 0 else None)
            left += rest
        hit = mean([(c.get("cached_tokens") or 0) / c["prompt_tokens"] for c in by[k] if c.get("prompt_tokens")])
        ax.text(left + 300, i, f"{left / 1000:.1f}K tokens, {100 * hit:.0f}% cached", va="center", fontsize=6.5, color=INK)
    ax.set_yticks(range(len(keys)), [f"{MODEL_NAMES[m].split(' (')[0]}, {SHORT[s]}" for m, s in keys])
    ax.invert_yaxis()
    ax.set_xlim(0, 45000)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v / 1000:.0f}K"))
    _style(ax, grid_axis="x")
    ax.set_xlabel("Prompt tokens per AppAgent call (mean)", color=INK)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.28), fontsize=6.5)
    fig.tight_layout()
    fig.savefig(out / "fig_tokens.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_per_task(d: Data, out: Path) -> None:
    """Terra: mean core steps per task (successful runs) in GUI-only vs GUI+DMI, sorted by the difference."""
    plt = _plt()
    rows = []
    for t in sorted({r["task"] for r in d.runs}):
        v = {s: mean([r["core_steps"] for r in d.groups[("terra", s)] if r["task"] == t and r.get("success")])
             for s in ("s1", "s3")}
        if None not in v.values():
            rows.append((v["s3"] - v["s1"], t, v["s1"], v["s3"]))
    rows.sort()
    fig, ax = plt.subplots(figsize=(3.3, 3.9))
    for i, (_, t, a, b) in enumerate(rows):
        ax.plot([a, b], [i, i], color=GRID, linewidth=1.6, zorder=1)
        ax.scatter(a, i, color=COLORS["s1"], s=14, zorder=2, label=SHORT["s1"] if i == 0 else None)
        ax.scatter(b, i, color=COLORS["s3"], s=14, zorder=2, marker="D", label=SHORT["s3"] if i == 0 else None)
    ax.set_yticks(range(len(rows)), [t.replace("_", " ") for _, t, _, _ in rows], fontsize=6.3)
    _style(ax, grid_axis="x")
    ax.set_xlabel("Core steps (mean of successful Terra runs)", color=INK)
    ax.legend(frameon=False, fontsize=6.5, ncol=2, loc="lower center", bbox_to_anchor=(0.4, 1.0))
    fig.tight_layout()
    fig.savefig(out / "fig_per_task.pdf", bbox_inches="tight")
    plt.close(fig)


def stability_results() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((ROOT_DIR / "stability").glob("*/*/result.json"))]


def fig_stability(out: Path) -> None:
    plt = _plt()
    res = {(r["app"], r["condition"]): r for r in stability_results()}
    apps = [a for a in APPS if any((a, c) in res for c in CONDS)]
    if not apps:
        return
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.2), sharey=True)
    panels = [("(a) Control IDs unchanged", lambda r: r["ids_unchanged"]),
              ("(b) Sampled core leaves reached by replay", lambda r: r["replay_ok"] / r["replay_n"])]
    for ax, (title, f) in zip(axes, panels):
        width = 0.26
        for i, c in enumerate(CONDS):
            for j, a in enumerate(apps):
                if (a, c) in res:
                    v = 100 * f(res[(a, c)])
                    x = j + (i - 1) * width
                    ax.bar(x, v, width * 0.9, color=COND_COLORS[c], label=c if j == 0 else None)
                    ax.text(x, v, f"{v:.0f}", ha="center", va="bottom", fontsize=6.5, color=INK)
        ax.set_xticks(range(len(apps)), [APP_NAME[a] for a in apps])
        ax.set_ylim(0, 110)
        _style(ax, "Percent" if ax is axes[0] else "")
        ax.set_title(title, loc="left", color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, ["relaunch", "window resize", "French UI"], frameon=False, ncol=3, loc="lower center",
               bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out / "fig_stability.pdf", bbox_inches="tight")
    plt.close(fig)


# ---- tables ----------------------------------------------------------------------------------------
def _tabular(cols: str, header: list[str], rows: list[list], groups: dict | None = None) -> str:
    lines = [f"\\begin{{tabular}}{{{cols}}}", r"\toprule", " & ".join(header) + r" \\", r"\midrule"]
    for i, r in enumerate(rows):
        if groups and i in groups:
            lines.append(groups[i])
        lines.append(" & ".join(str(c) for c in r) + r" \\")
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def tab_main(d: Data) -> str:
    rows = []
    for mk, s in d.configs():
        x = summary(d.groups[(mk, s)])
        rows.append([MODEL_NAMES[mk].split(" (")[0], "GUI+DMI" if s == "s3" else "GUI-only",
                     "Nav.\\ forest" if s != "s1" else "--", f"{100 * x['sr']:.1f} ({x['succ']}/{x['n']})",
                     f"{x['steps']:.2f}", f"{x['time']:.1f}", f"{x['tokens'] / 1000:.1f}K", f"{x['cost']:.4f}"])
    return _tabular("llllrrrr", ["Model", "Interface", "Knowledge", "SR \\% (succ./runs)", "Steps", "Time (s)",
                                 "Tokens", "Cost (\\$)"], rows)


def tab_build(d: Data) -> str:
    from .analysis import config_items
    rows = []
    for app in ("pages", "numbers", "keynote", "calculator"):
        from ..model.build import load_config
        p = d.topo_root / app / load_config(app)["version"] / "crawl_meta.json"
        if not p.exists():
            continue
        m = json.loads(p.read_text())
        x = m["metrics"]
        ctx = len({c["name"] for c in m["contexts"]})
        rows.append([APP_NAME[app], f"{m['crawl_seconds'] / 60:.0f}", ctx, x["observed_controls"], x["blocked_controls"],
                     x["ung_nodes"], x["ung_edges"], x["forest_nodes"], x["shared_subtrees"], x["core_nodes"],
                     f"{x['core_tokens'] / 1000:.1f}K", f"{100 * x['coverage']:.0f}", config_items(app).split(" + ")[0]])
    return _tabular("lrrrrrrrrrrrr", ["App", "Min", "Ctx", "Observed", "Blocked", "UNG nodes", "UNG edges",
                                      "Forest nodes", "Shared", "Core nodes", "Core tok.", "Cov.\\,\\%", "Config"], rows)


def tab_stability() -> str:
    rows = [[APP_NAME[r["app"]], {"language": "French UI", "resize": "window resize"}.get(r["condition"], r["condition"]),
             f"{100 * r['ids_unchanged']:.1f}", r["added"], r["removed"], f"{r['replay_ok']}/{r['replay_n']}"]
            for r in sorted(stability_results(), key=lambda r: (APPS.index(r["app"]), CONDS.index(r["condition"])))]
    return _tabular("llrrrr", ["App", "Condition", "IDs unchanged \\%", "Added", "Removed", "Replay reached"], rows)


def tab_tasks(d: Data) -> str:
    _, tasks = load_tasks()
    rows, groups = [], {}
    for t in sorted([t for t in tasks if not t.get("extra")], key=lambda t: (APPS.index(t["app"]), bool(t.get("osworld")))):
        res = []
        for s in ("s1", "s2", "s3"):
            rs = [r for r in d.groups[("terra", s)] if r["task"] == t["id"]]
            ok = [r for r in rs if r.get("success")]
            res.append(f"{len(ok)}/{len(rs)}" + (f" ({mean([r['core_steps'] for r in ok]):.1f})" if ok else ""))
        src = OSWORLD_LABEL.get(t["osworld"][:8], t["osworld"][:8]) if t.get("osworld") else "--"
        if not rows or rows[-1][0] != APP_NAME[t["app"]]:
            groups[len(rows)] = f"\\multicolumn{{6}}{{l}}{{\\emph{{{APP_NAME[t['app']]}}}}} \\\\"
        rows.append([APP_NAME[t["app"]], f"\\texttt{{{tex(t['id'].split('_', 1)[1])}}}", TIER[t["tier"]], src, *res])
    rows = [r[1:] for r in rows]
    return _tabular("lllrrr", ["Task", "Tier", "OSW", "GUI-only", "+forest", "GUI+DMI"], rows, groups)


def tab_overhead(d: Data) -> str:
    by = _app_calls(d)
    rows = []
    for k in d.configs():
        cs = by.get(k)
        if not cs:
            continue
        rows.append([MODEL_NAMES[k[0]].split(" (")[0], SHORT[k[1]], len(cs),
                     *[f"{mean([f(c) for c in cs]):,.0f}" for _, f in SECTIONS],
                     f"{mean([c['prompt_tokens'] for c in cs]):,.0f}",
                     f"{100 * mean([(c.get('cached_tokens') or 0) / c['prompt_tokens'] for c in cs if c.get('prompt_tokens')]):.0f}",
                     f"{mean([c.get('latency_s') for c in cs]):.1f}"])
    return _tabular("llrrrrrrrr", ["Model", "Interface", "Calls", "Instr.", "Forest", "Controls", "Screenshot",
                                   "Prompt", "Cached \\%", "Latency (s)"], rows)


# ---- numbers ----------------------------------------------------------------------------------------
def numbers(d: Data) -> str:
    m = []
    for mk, s in d.configs():
        x = summary(d.groups[(mk, s)])
        key = f"{mk.title()}{MAC[s]}"
        m += [macro(f"SR{key}", f"{100 * x['sr']:.1f}\\%"), macro(f"Succ{key}", f"{x['succ']}/{x['n']}"),
              macro(f"Steps{key}", f"{x['steps']:.2f}"), macro(f"Time{key}", f"{x['time']:.1f}"),
              macro(f"Cost{key}", f"{x['cost']:.3f}"),
              macro(f"Sd{key}", f"{x['steps_sd']:.2f}" if x["steps_sd"] is not None else "--")]
    for mk in ("terra", "luna"):
        if d.groups.get((mk, "s1")) and d.groups.get((mk, "s3")):
            c1, c3 = summary(d.groups[(mk, "s1")])["cost"], summary(d.groups[(mk, "s3")])["cost"]
            m.append(macro(f"CostPremium{mk.title()}", f"{100 * (c3 / c1 - 1):.0f}\\%"))
    for mk, x in normalized_core_steps(d).items():
        for s in ("s1", "s2", "s3"):
            if x.get(s) is not None:
                m.append(macro(f"Core{mk.title()}{MAC[s]}", f"{x[s]:.2f}"))
        m.append(macro(f"CommonTasks{mk.title()}", len(x["tasks"])))
    by = _app_calls(d)
    for k, cs in by.items():
        key = f"{k[0].title()}{MAC[k[1]]}"
        m += [macro(f"Prompt{key}", f"{mean([c['prompt_tokens'] for c in cs]) / 1000:.1f}K"),
              macro(f"Cache{key}", f"{100 * mean([(c.get('cached_tokens') or 0) / c['prompt_tokens'] for c in cs if c.get('prompt_tokens')]):.0f}\\%"),
              macro(f"Latency{key}", f"{mean([c.get('latency_s') for c in cs]):.1f}")]
    if ("terra", "s1") in by and ("terra", "s3") in by:
        extra = mean([c["prompt_tokens"] for c in by[("terra", "s3")]]) - mean([c["prompt_tokens"] for c in by[("terra", "s1")]])
        topo = mean([c["sections"].get("topology", 0) for c in by[("terra", "s3")]])
        m += [macro("ExtraTokensTerra", f"{extra / 1000:.1f}K"), macro("TopoShareTerra", f"{100 * topo / extra:.0f}\\%")]
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    visits = [a for a in d.actions if a.get("function") == "visit" and a["run_id"] in run_cfg]
    s3acts = [a for a in d.actions if run_cfg.get(a["run_id"], ("", ""))[1] == "s3" and a.get("function")]
    cmds = [c for a in visits for c in (a.get("result") or {}).get("results", [])]
    m += [macro("VisitCalls", len(visits)), macro("VisitCmds", len(cmds)), macro("VisitCmdsOk", sum(bool(c.get("ok")) for c in cmds)),
          macro("GuiShareDmi", f"{100 * sum(a['function'] in GUI_FUNCS for a in s3acts) / len(s3acts):.0f}\\%")]
    for mk in ("terra", "luna"):
        rs = [r for r, (m_, s) in run_cfg.items() if m_ == mk and s == "s3"]
        used = {a["run_id"] for a in visits}
        if rs:
            m.append(macro(f"VisitRuns{mk.title()}", f"{sum(r in used for r in rs)}/{len(rs)}"))
        ok = [r for r in d.groups.get((mk, "s3"), []) if r.get("success")]
        if ok:
            one = sum(r.get("steps") == 4 for r in ok)
            m += [macro(f"OneShot{mk.title()}", f"{one}/{len(ok)}"), macro(f"OneShotPct{mk.title()}", f"{100 * one / len(ok):.0f}\\%")]
    m += [macro("Runs", len(d.runs)), macro("Failures", len(failure_rows(d))),
          macro("Excluded", len(failure_rows(d, harness=True))),
          macro("SweepCost", f"{sum(r.get('cost') or 0 for r in d.runs):.2f}"),
          macro("SweepCalls", sum(r.get("llm_calls") or 0 for r in d.runs))]
    from ..model.build import load_config
    for app in ("pages", "numbers", "keynote"):
        v = load_config(app)["version"]
        for suffix, tag in (("", ""), ("_unfiltered", "Unfiltered")):
            mp = d.topo_root / app / f"{v}{suffix}" / "crawl_meta.json"
            if mp.exists():
                meta = json.loads(mp.read_text())
                x = meta["metrics"]
                key = f"{app.title()}{tag}"
                m += [macro(f"Cov{key}", f"{100 * x['coverage']:.0f}\\%"), macro(f"CoreTok{key}", f"{x['core_tokens'] / 1000:.1f}K")]
                if not tag:
                    m += [macro(f"CrawlMin{key}", f"{meta['crawl_seconds'] / 60:.0f}"), macro(f"Probes{key}", sum(c.get("probes", 0) for c in meta["contexts"])),
                          macro(f"Relaunch{key}", sum(c.get("restore_reset", 0) for c in meta["contexts"]))]
    starts, ends = [r["started"] for r in d.runs if r.get("started")], [r["ended"] for r in d.runs if r.get("ended")]
    if starts and ends:
        m.append(macro("SweepMinutes", f"{(max(ends) - min(starts)) / 60:.0f}"))
    rng = lambda xs, f="{:.0f}": f"{f.format(min(xs))}--{f.format(max(xs))}"
    metas = [json.loads((d.topo_root / a / load_config(a)["version"] / "crawl_meta.json").read_text())
             for a in ("pages", "numbers", "keynote")]
    from .analysis import config_items
    m += [macro("RangeCrawlMin", rng([x["crawl_seconds"] / 60 for x in metas])),
          macro("RangeConfig", rng([int(config_items(a).split(" + ")[0]) for a in ("pages", "numbers", "keynote")])),
          macro("SharedRules", config_items("pages").split(" + ")[1].split()[0])]
    stab = stability_results()
    for cond, tag in (("relaunch", "Relaunch"), ("language", "Language")):
        rs = [r for r in stab if r["condition"] == cond]
        if rs:
            m += [macro(f"RangeIds{tag}", rng([100 * r["ids_unchanged"] for r in rs])),
                  macro(f"RangeReplay{tag}", rng([100 * r["replay_ok"] / r["replay_n"] for r in rs])),
                  macro(f"RangeReplayFail{tag}", rng([100 - 100 * r["replay_ok"] / r["replay_n"] for r in rs]))]
    for r in stab:
        key = f"{r['app'].title()}{r['condition'].title()}"
        m += [macro(f"Ids{key}", f"{100 * r['ids_unchanged']:.0f}\\%"), macro(f"Replay{key}", f"{r['replay_ok']}/{r['replay_n']}")]
    return "% generated by macdmi.eval.paper_outputs; do not edit\n" + "\n".join(m) + "\n"


def write(d: Data, out: Path) -> Path:
    (out / "figures").mkdir(parents=True, exist_ok=True)
    for f in (fig_steps_cost, fig_tokens, fig_per_task):
        f(d, out / "figures")
    fig_stability(out / "figures")
    for name, text in (("tab_main", tab_main(d)), ("tab_build", tab_build(d)), ("tab_stability", tab_stability()),
                       ("tab_tasks", tab_tasks(d)), ("tab_overhead", tab_overhead(d)), ("numbers", numbers(d))):
        (out / f"{name}.tex").write_text(text)
    return out
