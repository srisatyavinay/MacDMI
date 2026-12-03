"""Paper outputs: vector figures, booktabs tables and number macros, all computed from the logged data
(the same Data and definitions as analysis.py). The LaTeX paper only \\input{}s these files, so no result
in it is typed by hand.

    python -m macdmi.eval.analysis final/complex --paper paper/generated --paper-tag Complex
    python -m macdmi.eval.analysis final/simple --paper paper/generated --paper-tag Simple

A tag suffixes the run-dependent files (tab_main_complex.tex, ...) and prefixes their macros (\\ComplexSRTerraGui);
the topology and stability outputs (tab_build, tab_stability, numbers_build) do not depend on the runs.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from types import SimpleNamespace
from pathlib import Path

from .analysis import (APPS, COLORS, GRID, INK, INK2, MODEL_NAMES, RETRIEVED, ROOT_DIR, Data, GUI_FUNCS,
                       failure_rows, mean, normalized_core_steps, summary)
from .tasks import load_tasks

SHORT = {"s1": "GUI-only", "s2": "GUI-only + forest", "s3": "GUI+DMI", "s4": "GUI+DMI (retrieved)"}
MAC = {"s1": "Gui", "s2": "Forest", "s3": "Dmi", "s4": "Ret"}  # setting names in macros (no digits in TeX names)
TIER = {"single-step": "single", "deep-navigation": "deep", "stateful": "stateful", "multi-step": "multi",
        "multi-surface": "multi-surface"}
# OSWorld-W task labels used in docs/TASKS_OSWORLD_W.md, keyed by the task id prefix
OSWORLD_LABEL = {"0e763496": "W3", "ecc2413d": "W9", "4188d3a4": "E2", "51b11269": "E3", "abed40dc": "E9",
                 "ecb0df7a": "E11", "9ec204e4": "P5", "ce88f674": "P7"}
APP_NAME = {"pages": "Pages", "numbers": "Numbers", "keynote": "Keynote", "calculator": "Calculator"}
CONDS = ("relaunch", "resize", "language")
COND_COLORS = dict(zip(CONDS, (COLORS["s1"], COLORS["s2"], COLORS["s3"])))
SECTIONS = [("Instructions", lambda c: c["sections"].get("system", 0)),
            ("Navigation forest", lambda c: c["sections"].get("topology", 0) + c["sections"].get(RETRIEVED, 0)),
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


def settings(d: Data) -> list[str]:
    return [s for s in SHORT if any(k[1] == s for k in d.groups)]


def app_core(d: Data) -> dict:
    """(model, app) -> normalized core steps over the app's tasks that every setting of the model solved."""
    out = {}
    for app in APPS:
        g = {k: [r for r in v if r["app"] == app] for k, v in d.groups.items()}
        for mk, x in normalized_core_steps(SimpleNamespace(groups={k: v for k, v in g.items() if v})).items():
            out[(mk, app)] = x
    return out


# ---- figures ---------------------------------------------------------------------------------------
def fig_steps_cost(d: Data, out: Path, sfx: str = "") -> None:
    """(a) normalized core steps and (b) mean cost per successful run, per model and interface."""
    plt = _plt()
    ncs = normalized_core_steps(d)
    models = [m for m in ("terra", "luna") if m in ncs]
    fig, axes = plt.subplots(1, 2, figsize=(6.8, 2.3))
    panels = [("(a) Core steps per task (tasks solved by all interfaces)", "Core LLM calls",
               lambda m, s: ncs[m].get(s), "{:.2f}"),
              ("(b) Cost per successful run", "US$", lambda m, s: summary(d.groups[(m, s)])["cost"]
               if d.groups.get((m, s)) else None, "{:.3f}")]
    sets = settings(d)
    for ax, (title, ylabel, val, f) in zip(axes, panels):
        width = 0.8 / len(sets)
        for i, s in enumerate(sets):
            for j, m in enumerate(models):
                v = val(m, s)
                if v is None:
                    continue
                x = j + (i - (len(sets) - 1) / 2) * width
                ax.bar(x, v, width * 0.9, color=COLORS[s], label=SHORT[s] if j == 0 else None)
                ax.text(x, v, f.format(v), ha="center", va="bottom", fontsize=5.5, color=INK)
        ax.set_xticks(range(len(models)), [MODEL_NAMES[m] for m in models])
        _style(ax, ylabel)
        ax.set_title(title, loc="left", color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, ncol=len(sets), loc="lower center", bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out / f"fig_steps_cost{sfx}.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_tokens(d: Data, out: Path, sfx: str = "") -> None:
    """Mean prompt tokens per AppAgent call, stacked by section, with the cache-hit share annotated."""
    plt = _plt()
    by = _app_calls(d)
    keys = [k for k in d.configs() if by.get(k)]
    fig, ax = plt.subplots(figsize=(6.8, 0.8 + 0.22 * len(keys)))
    right = 0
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
        right = max(right, left)
    ax.set_yticks(range(len(keys)), [f"{MODEL_NAMES[m].split(' (')[0]}, {SHORT[s]}" for m, s in keys])
    ax.invert_yaxis()
    ax.set_xlim(0, right * 1.4)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v / 1000:.0f}K"))
    _style(ax, grid_axis="x")
    ax.set_xlabel("Prompt tokens per AppAgent call (mean)", color=INK)
    ax.legend(frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.45, -0.9 / (0.8 + 0.22 * len(keys))), fontsize=6.5)
    fig.tight_layout()
    fig.savefig(out / f"fig_tokens{sfx}.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_per_task(d: Data, out: Path, sfx: str = "", model: str = "terra") -> None:
    """One model: mean core steps per task (successful runs) for GUI-only and the DMI settings, sorted by
    the GUI+DMI minus GUI-only difference (DMI better at the bottom)."""
    plt = _plt()
    sets = [s for s in ("s1", "s3", "s4") if d.groups.get((model, s))]
    marks = {"s1": "o", "s3": "D", "s4": "s"}
    rows = []
    for t in sorted({r["task"] for r in d.runs}):
        v = {s: mean([r["core_steps"] for r in d.groups[(model, s)] if r["task"] == t and r.get("success")]) for s in sets}
        if None not in v.values():
            rows.append((v[sets[1]] - v["s1"], t, v))
    rows.sort(key=lambda r: (r[0], r[1]))
    fig, ax = plt.subplots(figsize=(3.3, 0.9 + 0.17 * len(rows)))
    for i, (_, t, v) in enumerate(rows):
        ax.plot([min(v.values()), max(v.values())], [i, i], color=GRID, linewidth=1.6, zorder=1)
        for s in sets:
            ax.scatter(v[s], i, color=COLORS[s], s=13, zorder=2, marker=marks[s], label=SHORT[s] if i == 0 else None)
    ax.set_yticks(range(len(rows)), [t.replace("_", " ") for _, t, _ in rows], fontsize=6.3)
    _style(ax, grid_axis="x")
    ax.set_xlabel(f"Core steps (mean of successful {MODEL_NAMES[model].split(' (')[0]} runs)", color=INK)
    ax.legend(frameon=False, fontsize=6.3, ncol=len(sets), loc="lower center", bbox_to_anchor=(0.4, 1.0))
    fig.tight_layout()
    fig.savefig(out / f"fig_per_task{sfx}.pdf", bbox_inches="tight")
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
def _tabular(cols: str, header: list[str], rows: list[list], groups: dict | None = None, top: str = "") -> str:
    lines = [f"\\begin{{tabular}}{{{cols}}}", r"\toprule", *([top] if top else []), " & ".join(header) + r" \\", r"\midrule"]
    for i, r in enumerate(rows):
        if groups and i in groups:
            lines.append(groups[i])
        lines.append(" & ".join(str(c) for c in r) + r" \\")
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def tab_main(d: Data) -> str:
    rows = []
    for mk, s in d.configs():
        x = summary(d.groups[(mk, s)])
        rows.append([MODEL_NAMES[mk].split(" (")[0], "GUI+DMI" if s in ("s3", "s4") else "GUI-only",
                     {"s1": "--", "s4": "Retrieved slice"}.get(s, "Nav.\\ forest"), f"{100 * x['sr']:.1f} ({x['succ']}/{x['n']})",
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
    """Per task: successes/runs (mean core steps of successful runs) per model and setting."""
    _, tasks = load_tasks()
    ids = {r["task"] for r in d.runs}
    tasks = sorted([t for t in tasks if t["id"] in ids], key=lambda t: (APPS.index(t["app"]), t["id"]))
    models = [m for m in ("terra", "luna") if any(k[0] == m for k in d.groups)]
    sets, tiers = settings(d), len({t["tier"] for t in tasks}) > 1
    rows, groups = [], {}
    for t in tasks:
        res = []
        for mk in models:
            for s in sets:
                rs = [r for r in d.groups.get((mk, s), []) if r["task"] == t["id"]]
                ok = [r for r in rs if r.get("success")]
                res.append(f"{len(ok)}/{len(rs)}" + (f" ({mean([r['core_steps'] for r in ok]):.1f})" if ok else ""))
        if not groups or rows[-1][0] != t["app"]:
            groups[len(rows)] = f"\\multicolumn{{{1 + tiers + len(res)}}}{{l}}{{\\emph{{{APP_NAME[t['app']]}}}}} \\\\"
        rows.append([t["app"], f"\\texttt{{{tex(t['id'].split('_', 1)[1])}}}", *([TIER[t["tier"]]] if tiers else []), *res])
    head = ["Task", *(["Tier"] if tiers else []), *[s.upper() for _ in models for s in sets]]
    lead = 1 + tiers
    top = " & ".join([""] * lead + [f"\\multicolumn{{{len(sets)}}}{{c}}{{{MODEL_NAMES[m].split(' (')[0]}}}" for m in models]) + r" \\ " \
        + " ".join(f"\\cmidrule(lr){{{lead + 1 + i * len(sets)}-{lead + (i + 1) * len(sets)}}}" for i in range(len(models)))
    return _tabular("l" * lead + "r" * (len(head) - lead), head, [r[1:] for r in rows], groups, top)


def tab_apps(d: Data) -> str:
    """Normalized core steps per app and model, over the app's tasks every setting solved."""
    ac, sets = app_core(d), settings(d)
    rows = [[MODEL_NAMES[mk].split(" (")[0], APP_NAME[app], len(x["tasks"]),
             *[f"{x[s]:.2f}" if x.get(s) is not None else "--" for s in sets]]
            for mk in ("terra", "luna") for app in APPS if (x := ac.get((mk, app)))]
    return _tabular("llr" + "r" * len(sets), ["Model", "App", "Tasks", *[s.upper() for s in sets]], rows)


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
def numbers(d: Data, P: str = "") -> str:
    """Run-dependent macros, each prefixed with the batch tag P."""
    m = []
    sets = settings(d)
    for mk, s in d.configs():
        x = summary(d.groups[(mk, s)])
        key = f"{mk.title()}{MAC[s]}"
        m += [macro(f"{P}SR{key}", f"{100 * x['sr']:.1f}\\%"), macro(f"{P}Succ{key}", f"{x['succ']}/{x['n']}"),
              macro(f"{P}Steps{key}", f"{x['steps']:.2f}"), macro(f"{P}Time{key}", f"{x['time']:.1f}"),
              macro(f"{P}Cost{key}", f"{x['cost']:.3f}"),
              macro(f"{P}Sd{key}", f"{x['steps_sd']:.2f}" if x["steps_sd"] is not None else "--")]
    for mk in ("terra", "luna"):
        for s in ("s2", "s3", "s4"):
            if d.groups.get((mk, "s1")) and d.groups.get((mk, s)):
                c1, c = summary(d.groups[(mk, "s1")])["cost"], summary(d.groups[(mk, s)])["cost"]
                t1, t = summary(d.groups[(mk, "s1")])["time"], summary(d.groups[(mk, s)])["time"]
                n1, n = summary(d.groups[(mk, "s1")])["steps"], summary(d.groups[(mk, s)])["steps"]
                m += [macro(f"{P}CostChange{mk.title()}{MAC[s]}", f"{100 * (c / c1 - 1):+.0f}\\%"),
                      macro(f"{P}StepsCut{mk.title()}{MAC[s]}", f"{100 * (1 - n / n1):.1f}\\%"),
                      macro(f"{P}TimeChange{mk.title()}{MAC[s]}", f"{100 * (t / t1 - 1):+.0f}\\%")]
    for mk, x in normalized_core_steps(d).items():
        for s in sets:
            if x.get(s) is not None:
                m.append(macro(f"{P}Core{mk.title()}{MAC[s]}", f"{x[s]:.2f}"))
                if s != "s1" and x.get("s1"):
                    m.append(macro(f"{P}CoreCut{mk.title()}{MAC[s]}", f"{100 * (1 - x[s] / x['s1']):.0f}\\%"))
        m.append(macro(f"{P}CommonTasks{mk.title()}", len(x["tasks"])))
    for (mk, app), x in app_core(d).items():
        for s in sets:
            if x.get(s) is not None:
                m.append(macro(f"{P}Core{mk.title()}{app.title()}{MAC[s]}", f"{x[s]:.2f}"))
    by = _app_calls(d)
    for k, cs in by.items():
        key = f"{k[0].title()}{MAC[k[1]]}"
        m += [macro(f"{P}Prompt{key}", f"{mean([c['prompt_tokens'] for c in cs]) / 1000:.1f}K"),
              macro(f"{P}Cache{key}", f"{100 * mean([(c.get('cached_tokens') or 0) / c['prompt_tokens'] for c in cs if c.get('prompt_tokens')]):.0f}\\%"),
              macro(f"{P}Latency{key}", f"{mean([c.get('latency_s') for c in cs]):.1f}")]
    for mk in ("terra", "luna"):
        for s in ("s2", "s3", "s4"):
            if (mk, "s1") in by and (mk, s) in by:
                extra = mean([c["prompt_tokens"] for c in by[(mk, s)]]) - mean([c["prompt_tokens"] for c in by[(mk, "s1")]])
                topo = mean([c["sections"].get("topology", 0) + c["sections"].get(RETRIEVED, 0) for c in by[(mk, s)]])
                m += [macro(f"{P}ExtraTokens{mk.title()}{MAC[s]}", f"{extra / 1000:.1f}K"),
                      macro(f"{P}TopoTokens{mk.title()}{MAC[s]}", f"{topo / 1000:.1f}K")]
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    visits = [a for a in d.actions if a.get("function") == "visit" and a["run_id"] in run_cfg]
    cmds = [c for a in visits for c in (a.get("result") or {}).get("results", [])]
    m += [macro(f"{P}VisitCalls", len(visits)), macro(f"{P}VisitCmds", len(cmds)),
          macro(f"{P}VisitCmdsOk", sum(bool(c.get("ok")) for c in cmds))]
    for code, n in Counter((c.get("error") or {}).get("code") for c in cmds if not c.get("ok")).items():
        m.append(macro(f"{P}VisitFail{str(code).title().replace('_', '')}", n))
    used = {a["run_id"] for a in visits}
    searched = {a["run_id"] for a in d.actions if a.get("function") == "search_controls"}
    for s in ("s3", "s4"):
        acts = [a for a in d.actions if run_cfg.get(a["run_id"], ("", ""))[1] == s and a.get("function")]
        if acts:
            m.append(macro(f"{P}GuiShare{MAC[s]}", f"{100 * sum(a['function'] in GUI_FUNCS for a in acts) / len(acts):.0f}\\%"))
        for mk in ("terra", "luna"):
            key = f"{mk.title()}{MAC[s]}"
            rs = [r for r, ms in run_cfg.items() if ms == (mk, s)]
            if rs:
                m.append(macro(f"{P}VisitRuns{key}", f"{sum(r in used for r in rs)}/{len(rs)}"))
                if s == "s4":
                    m.append(macro(f"{P}SearchRuns{key}", f"{sum(r in searched for r in rs)}/{len(rs)}"))
            ok = [r for r in d.groups.get((mk, s), []) if r.get("success")]
            if ok:
                one = sum(r.get("steps") == 4 for r in ok)
                m += [macro(f"{P}OneShot{key}", f"{one}/{len(ok)}"), macro(f"{P}OneShotPct{key}", f"{100 * one / len(ok):.0f}\\%")]
    m += [macro(f"{P}Runs", len(d.runs)), macro(f"{P}Tasks", len({r['task'] for r in d.runs})),
          macro(f"{P}Failures", len(failure_rows(d))), macro(f"{P}Excluded", len(d.set_aside)),
          macro(f"{P}SweepCost", f"{sum(r.get('cost') or 0 for r in d.runs):.2f}"),
          macro(f"{P}SweepCalls", sum(r.get("llm_calls") or 0 for r in d.runs)),
          macro(f"{P}RunHours", f"{sum(r['ended'] - r['started'] for r in d.runs if r.get('started') and r.get('ended')) / 3600:.1f}")]
    return "% generated by macdmi.eval.paper_outputs; do not edit\n" + "\n".join(m) + "\n"


def build_numbers(d: Data) -> str:
    """Topology and stability macros (independent of the runs)."""
    m = []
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


def write(d: Data, out: Path, tag: str = "") -> Path:
    sfx = f"_{tag.lower()}" if tag else ""
    (out / "figures").mkdir(parents=True, exist_ok=True)
    for f in (fig_steps_cost, fig_tokens, fig_per_task):
        f(d, out / "figures", sfx)
    fig_stability(out / "figures")
    for name, text in ((f"tab_main{sfx}", tab_main(d)), ("tab_build", tab_build(d)), ("tab_stability", tab_stability()),
                       (f"tab_tasks{sfx}", tab_tasks(d)), (f"tab_overhead{sfx}", tab_overhead(d)),
                       (f"tab_apps{sfx}", tab_apps(d)), (f"numbers{sfx}", numbers(d, tag)), ("numbers_build", build_numbers(d))):
        (out / f"{name}.tex").write_text(text)
    return out
