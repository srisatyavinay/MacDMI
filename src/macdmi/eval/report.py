"""Outputs of the final-round research paper (paper/report/, ICML 2026 template): number macros, LaTeX tables and
figures, all computed from logged data through `analysis.Data` (never typed by hand).

    python -m macdmi.eval.report [--out paper/report/generated]

Inputs: results/final/{complex,simple}, topologies/<app>/16.0*/crawl_meta.json, stability/<app>/<cond>/result.json.
Definitions are analysis.py's (the DMI paper's §5.3): SR over all runs; steps, time, tokens and $ over successful runs;
core steps = steps - 3; normalized = averaged per task, then over the tasks every compared interface solved.
Uncertainty: percentile bootstrap over tasks (paired, 10,000 resamples, fixed seed) for the relative cut in normalized
core steps against S1; with 2 runs per cell, run-level variance is folded into the per-task means.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from .analysis import (APPS, COLORS, DMI, GUI_FUNCS, INK, INK2, GRID, ROOT_DIR, SETTINGS, Data, config_items,
                       failure_rows, load_config, mean, summary)
from .runner import COMPLEX_TASKS, SIMPLE_TASKS
from .tasks import load_tasks

SUITES = {"Ms": "final/complex", "Ss": "final/simple"}  # multi-surface, single-surface
SUITE_NAMES = {"Ms": "Multi-surface", "Ss": "Single-surface"}
MODELS = {"terra": "Terra", "luna": "Luna"}
ROMAN = {"s1": "SI", "s2": "SII", "s3": "SIII", "s4": "SIV"}
LABEL = {"s1": "S1 GUI-only", "s2": "S2 GUI + forest", "s3": "S3 GUI+DMI", "s4": "S4 GUI+DMI, retrieved"}
STAB = {"relaunch": ("Relaunch", "#6a4ce2"), "resize": ("Resize", "#ee7fac"), "language": ("French UI", "#008a17")}
BOOT, SEED = 10_000, 585


# ---- helpers -------------------------------------------------------------------------------------------
def pct(x: float, nd: int = 0, signed: bool = False) -> str:
    s = f"{abs(100 * x):.{nd}f}\\%"
    return (("$-$" if x < 0 else "$+$") + s) if signed else (("$-$" if x < 0 else "") + s)


def num(x: float, nd: int = 2) -> str:
    return f"{x:,.{nd}f}".replace(",", "{,}")


def per_task_core(d: Data, mk: str, s: str, tasks) -> dict:
    return {t: mean([r["core_steps"] for r in d.groups[(mk, s)] if r["task"] == t and r.get("success")]) for t in tasks}


def common_tasks(d: Data, mk: str, app: str | None = None) -> list[str]:
    solved = [{r["task"] for r in d.groups[(mk, s)] if r.get("success") and (app is None or r["app"] == app)}
              for s in SETTINGS]
    return sorted(set.intersection(*solved))


def core(d: Data, mk: str, s: str, app: str | None = None) -> float:
    return mean(per_task_core(d, mk, s, common_tasks(d, mk, app)).values())


def boot_cut(d: Data, mk: str, s: str, base: str = "s1") -> tuple[float, float, float, int, int]:
    """Relative change of normalized core steps (s vs base): point, 95% CI low/high, tasks better, tasks."""
    tasks = common_tasks(d, mk)
    x, y = per_task_core(d, mk, s, tasks), per_task_core(d, mk, base, tasks)
    rng = random.Random(SEED)
    stats = []
    for _ in range(BOOT):
        smp = [rng.choice(tasks) for _ in tasks]
        stats.append(sum(x[t] for t in smp) / sum(y[t] for t in smp) - 1)
    stats.sort()
    point = sum(x.values()) / sum(y.values()) - 1
    return point, stats[int(0.025 * BOOT)], stats[int(0.975 * BOOT) - 1], sum(x[t] < y[t] for t in tasks), len(tasks)


def boot_ci(vals: list[float]) -> tuple[float, float]:
    rng = random.Random(SEED)
    ms = sorted(sum(rng.choice(vals) for _ in vals) / len(vals) for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT) - 1]


def app_calls(d: Data, mk: str, s: str) -> list[dict]:
    rid = {r["run_id"] for r in d.groups[(mk, s)]}
    return [c for c in d.calls if c["run_id"] in rid and c.get("agent") == "app"]


def stability() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted((ROOT_DIR / "stability").glob("*/*/result.json"))]


def crawl_meta(app: str, unfiltered: bool = False) -> dict | None:
    p = ROOT_DIR / "topologies" / app / (load_config(app)["version"] + ("_unfiltered" if unfiltered else "")) / "crawl_meta.json"
    return json.loads(p.read_text()) if p.exists() else None


# ---- macros --------------------------------------------------------------------------------------------
def macros(D: dict[str, Data]) -> list[tuple[str, str]]:
    m: list[tuple[str, str]] = []
    add = lambda k, v: m.append((k, v))
    allruns = [r for d in D.values() for r in d.runs]
    add("Runs", str(len(allruns)))
    add("Tasks", str(len({r["task"] for r in allruns})))
    add("AgentCalls", num(sum(r["llm_calls"] for r in allruns), 0))
    add("RunCost", "\\$" + num(sum(r["cost"] + r.get("retrieval_cost", 0) for r in allruns), 2))
    add("RunHours", num(sum(r["ended"] - r["started"] for r in allruns) / 3600, 1))
    add("SetAside", str(sum(len(d.set_aside) for d in D.values())))
    for mk, M in MODELS.items():
        rs = [r for r in allruns if r["model_key"] == mk]
        add(f"{M}Succ", f"{sum(r['success'] for r in rs)}/{len(rs)}")
    for S, d in D.items():
        add(f"{S}Runs", str(len(d.runs)))
        add(f"{S}Tasks", str(len({r["task"] for r in d.runs})))
        for mk, M in MODELS.items():
            P = f"{S}{M}"
            add(f"{P}Common", str(len(common_tasks(d, mk))))
            sm = {s: summary(d.groups[(mk, s)]) for s in SETTINGS}
            add(f"{P}Succ", f"{sum(x['succ'] for x in sm.values())}/{sum(x['n'] for x in sm.values())}")
            for s in SETTINGS:
                R, x = ROMAN[s], sm[s]
                calls = app_calls(d, mk, s)
                add(f"{P}SR{R}", f"{x['succ']}/{x['n']}")
                add(f"{P}Steps{R}", num(x["steps"]))
                add(f"{P}Core{R}", num(core(d, mk, s)))
                add(f"{P}Time{R}", num(x["time"], 1))
                add(f"{P}Cost{R}", "\\$" + num(x["cost"], 3))
                add(f"{P}Tok{R}", num(x["tokens"] / 1000, 1) + "K")
                add(f"{P}Prompt{R}", num(mean([c["prompt_tokens"] for c in calls]) / 1000, 1) + "K")
                add(f"{P}Topo{R}", num(mean([c["sections"].get("topology", 0) + c["sections"].get(
                    "user:Controls retrieved from the navigation forest", 0) for c in calls]) / 1000, 1) + "K")
                add(f"{P}Cache{R}", pct(mean([(c.get("cached_tokens") or 0) / c["prompt_tokens"] for c in calls])))
                add(f"{P}Lat{R}", num(mean([c["latency_s"] for c in calls]), 1))
                if s == "s1":
                    continue
                p, lo, hi, better, n = boot_cut(d, mk, s)
                add(f"{P}CoreCut{R}", pct(-p))
                add(f"{P}CoreCut{R}Lo", pct(-hi))
                add(f"{P}CoreCut{R}Hi", pct(-lo))
                add(f"{P}CoreChg{R}", pct(p, signed=True))
                add(f"{P}CoreChg{R}CI", f"{pct(lo, signed=True)} to {pct(hi, signed=True)}")
                add(f"{P}Better{R}", f"{better}/{n}")
                add(f"{P}StepsCut{R}", pct(1 - x["steps"] / sm["s1"]["steps"], 1))
                add(f"{P}TimeChange{R}", pct(x["time"] / sm["s1"]["time"] - 1, 0, signed=True))
                add(f"{P}CostChange{R}", pct(x["cost"] / sm["s1"]["cost"] - 1, 0, signed=True))
                if s in DMI:
                    ok = [r for r in d.groups[(mk, s)] if r.get("success")]
                    add(f"{P}OneShot{R}", pct(sum(r["steps"] == 4 for r in ok) / len(ok)))
            # S4 against S3 (prompt size and core steps)
            add(f"{P}PromptRatioSIV", num(mean([c["prompt_tokens"] for c in app_calls(d, mk, "s4")]) /
                                          mean([c["prompt_tokens"] for c in app_calls(d, mk, "s3")]), 2))
            for app in APPS:
                for s in SETTINGS:
                    add(f"{P}{app.capitalize()}Core{ROMAN[s]}", num(core(d, mk, s, app)))
                ts = common_tasks(d, mk, app)  # tasks where declaring did not help: S3 core steps >= S1
                c1, c3 = per_task_core(d, mk, "s1", ts), per_task_core(d, mk, "s3", ts)
                add(f"{P}{app.capitalize()}NoGainSIII", f"{sum(c3[x] >= c1[x] for x in ts)}/{len(ts)}")
        executor_macros(d, S, add)
        fails = failure_rows(d)
        add(f"{S}Failures", str(len(fails)))
        add(f"{S}FailuresUnconfirmed", str(sum(not r["confirmed"] for r in fails)))
    build_macros(add)
    return m


def executor_macros(d: Data, S: str, add) -> None:
    run_cfg = {r["run_id"]: (r["model_key"], r["setting"]) for r in d.runs}
    visits = [a for a in d.actions if a.get("function") == "visit"]
    cmds = [c for a in visits for c in (a.get("result") or {}).get("results", [])]
    targets = [t for a in visits for t in (a.get("args") or {}).get("target_funcs") or [] if isinstance(t, dict)]
    codes = Counter((c.get("error") or {}).get("code") for c in cmds if not c.get("ok"))
    dmi = [a for a in d.actions if run_cfg.get(a["run_id"], ("", ""))[1] in DMI and a.get("function")]
    gui = [a for a in dmi if a["function"] in GUI_FUNCS]
    add(f"{S}VisitCalls", str(len(visits)))
    add(f"{S}VisitTargets", str(len(targets)))
    add(f"{S}VisitTextTargets", str(sum("text" in t for t in targets)))
    add(f"{S}VisitCmds", str(len(cmds)))
    add(f"{S}VisitOk", str(sum(c.get("ok", False) for c in cmds)))
    add(f"{S}VisitOkPct", pct(sum(c.get("ok", False) for c in cmds) / len(cmds), 1))
    for code in ("PARSE_ERROR", "NOT_FOUND", "TIMEOUT"):
        add(f"{S}Visit{code.title().replace('_', '')}", str(codes.get(code, 0)))
    add(f"{S}VisitSecs", num(mean([c.get("seconds") for c in cmds]), 1))
    add(f"{S}VisitPath", num(mean([len(c.get("path", [])) for c in cmds]), 1))
    add(f"{S}Fuzzy", str(sum(c.get("fuzzy", 0) for c in cmds)))
    add(f"{S}GuiShare", pct(len(gui) / len(dmi)))
    add(f"{S}GuiClicks", str(sum(a["function"] == "click_input" for a in gui)))
    add(f"{S}GuiActions", str(len(gui)))
    used = {a["run_id"] for a in visits}
    searched = {a["run_id"] for a in d.actions if a.get("function") == "search_controls"}
    for mk, M in MODELS.items():
        for s in DMI:
            rs = [r for r, v in run_cfg.items() if v == (mk, s)]
            add(f"{S}{M}VisitRuns{ROMAN[s]}", f"{sum(r in used for r in rs)}/{len(rs)}")
        rs = [r for r, v in run_cfg.items() if v == (mk, "s4")]
        add(f"{S}{M}SearchRuns", f"{sum(r in searched for r in rs)}/{len(rs)}")
    queries = [(a.get("args") or {}).get("query", "").lower() for a in d.actions if a.get("function") == "search_controls"]
    add(f"{S}Searches", str(len(queries)))
    add(f"{S}SearchFontSize", str(sum("font size" in q or "text size" in q for q in queries)))
    errs = [c for c in cmds if not c.get("ok")]
    add(f"{S}VisitParseEntryRef", str(sum("entry_ref_id" in (c.get("error") or {}).get("message", "") for c in errs
                                          if (c.get("error") or {}).get("code") == "PARSE_ERROR")))
    ok = {r["run_id"]: r.get("success") for r in d.runs}
    err_runs = {a["run_id"] for a in visits if any(not c.get("ok") for c in (a.get("result") or {}).get("results", []))}
    add(f"{S}VisitErrRuns", str(len(err_runs)))
    add(f"{S}VisitErrRunsFailed", str(sum(not ok[r] for r in err_runs)))


def build_macros(add) -> None:
    stab = stability()
    for app in APPS:
        x = crawl_meta(app)
        A = app.capitalize()
        add(f"Crawl{A}", num(x["crawl_seconds"] / 60, 0))
        add(f"CoreTok{A}", num(x["metrics"]["core_tokens"] / 1000, 1) + "K")
        add(f"Cov{A}", pct(x["metrics"]["coverage"]))
        u = crawl_meta(app, unfiltered=True)
        if u:
            add(f"CovRaw{A}", pct(u["metrics"]["coverage"]))
            add(f"CoreTokRaw{A}", num(u["metrics"]["core_tokens"] / 1000, 1) + "K")
    lang = [r["ids_unchanged"] for r in stab if r["condition"] == "language"]
    rel = [r["replay_ok"] / r["replay_n"] for r in stab if r["condition"] == "relaunch"]
    fr = [r["replay_ok"] / r["replay_n"] for r in stab if r["condition"] == "language"]
    add("StabLeaves", str(stab[0]["replay_n"]))
    add("IdsFrenchRange", f"{pct(min(lang))}--{pct(max(lang))}")
    add("ReplayRelaunchRange", f"{pct(min(rel))}--{pct(max(rel))}")
    add("ReplayFrenchRange", f"{pct(min(fr))}--{pct(max(fr))}")
    add("IdsStableRelaunch", pct(min(r["ids_unchanged"] for r in stab if r["condition"] in ("relaunch", "resize"))))
    shared = config_items("pages").split(" + ")[1].split()[0]
    add("SharedRules", shared)
    xs = {a: crawl_meta(a) for a in APPS}
    for a, x in xs.items():
        relaunch = sum(c.get("restore_reset", 0) for c in x["contexts"]) / sum(c["probes"] for c in x["contexts"])
        add(f"RelaunchPct{a.capitalize()}", pct(relaunch))
    add("CrawlMax", num(max(x["crawl_seconds"] for x in xs.values()) / 60, 0))
    tok = [x["metrics"]["tokens_per_control"] for x in xs.values()]
    add("TokPerControlRange", f"{num(min(tok), 0)}--{num(max(tok), 0)}")
    core_tok = [x["metrics"]["core_tokens"] / 1000 for x in xs.values()]
    add("CoreTokRange", f"{num(min(core_tok), 0)}--{num(max(core_tok), 0)}K")
    own = [int(config_items(a).split()[0]) for a in APPS]
    add("ConfigRange", f"{min(own)}--{max(own)}")


# ---- tables --------------------------------------------------------------------------------------------
def tab_main(D: dict[str, Data]) -> str:
    rows = []
    for S, d in D.items():
        rows.append(f"\\multicolumn{{9}}{{l}}{{\\textit{{{SUITE_NAMES[S]} tasks ({len({r['task'] for r in d.runs})} tasks, "
                    f"{len(d.runs)} runs)}}}} \\\\")
        for mk, M in MODELS.items():
            for i, s in enumerate(SETTINGS):
                x = summary(d.groups[(mk, s)])
                cut = "" if s == "s1" else pct(boot_cut(d, mk, s)[0], 0, signed=True)
                rows.append(" & ".join([M if i == 0 else "", LABEL[s], f"{x['succ']}/{x['n']}", num(x["steps"]),
                                        num(core(d, mk, s)), cut, num(x["time"], 1), num(x["tokens"] / 1000, 0),
                                        num(1000 * x["cost"], 1)]) + " \\\\")
            rows.append("\\addlinespace[2pt]" if mk == "terra" else "")
        rows.append("\\midrule" if S == "Ms" else "")
    return ("\\begin{tabular}{llrrrrrrr}\n\\toprule\nModel & Interface & Solved & Steps & Core & $\\Delta$Core & Time (s) & "
            "Tokens (K) & m\\$ \\\\\n\\midrule\n" + "\n".join(r for r in rows if r) + "\n\\bottomrule\n\\end{tabular}\n")


def tab_build() -> str:
    xs = {a: crawl_meta(a) for a in APPS}
    us = {a: crawl_meta(a, unfiltered=True) for a in APPS}
    restore = lambda x: sum(c.get("restore_reset", 0) for c in x["contexts"])
    rows = [("Crawl time (min)", lambda a, x: num(x["crawl_seconds"] / 60, 0)),
            ("Contexts", lambda a, x: str(len({c["name"] for c in x["contexts"]}))),
            ("Probes", lambda a, x: num(sum(c["probes"] for c in x["contexts"]), 0)),
            ("Relaunches", lambda a, x: str(restore(x))),
            ("Controls observed", lambda a, x: num(x["metrics"]["observed_controls"], 0)),
            ("Graph nodes", lambda a, x: num(x["metrics"]["ung_nodes"], 0)),
            ("Graph edges", lambda a, x: num(x["metrics"]["ung_edges"], 0)),
            ("Forest nodes (shared)", lambda a, x: f"{num(x['metrics']['forest_nodes'], 0)} ({x['metrics']['shared_subtrees']})"),
            ("Core nodes", lambda a, x: num(x["metrics"]["core_nodes"], 0)),
            ("Core tokens", lambda a, x: num(x["metrics"]["core_tokens"] / 1000, 1) + "K"),
            ("Tokens per control", lambda a, x: num(x["metrics"]["tokens_per_control"], 1)),
            ("Coverage after rules", lambda a, x: pct(x["metrics"]["coverage"])),
            ("Coverage before rules", lambda a, x: pct(us[a]["metrics"]["coverage"]) if us[a] else "--"),
            ("Config items (app + shared)", lambda a, x: config_items(a).replace(" shared", "").replace(" + ", "+"))]
    body = "\n".join(f"{n} & " + " & ".join(f(a, xs[a]) for a in APPS) + " \\\\" for n, f in rows)
    return "\\begin{tabular}{lrrr}\n\\toprule\n & Pages & Numbers & Keynote \\\\\n\\midrule\n" + body + \
        "\n\\bottomrule\n\\end{tabular}\n"


def tab_pertask(D: dict[str, Data]) -> str:
    keys = [(mk, s) for mk in MODELS for s in SETTINGS]
    rows = []
    for S, d in D.items():
        rows.append(f"\\multicolumn{{9}}{{l}}{{\\textit{{{SUITE_NAMES[S]}}}}} \\\\")
        order = COMPLEX_TASKS if S == "Ms" else SIMPLE_TASKS
        for t in order:
            cells = []
            for k in keys:
                rs = [r for r in d.groups[k] if r["task"] == t]
                ok = [r for r in rs if r.get("success")]
                v = num(mean([r["steps"] for r in ok]), 1) if ok else "--"
                cells.append(v if len(ok) == len(rs) else f"{v}$^{{{len(ok)}/{len(rs)}}}$")
            rows.append("\\texttt{" + t.replace("_", "\\_") + "} & " + " & ".join(cells) + " \\\\")
        rows.append("\\midrule" if S == "Ms" else "")
    head = " & ".join(f"S{i + 1}" for i in range(4))
    return ("\\begin{tabular}{lrrrrrrrr}\n\\toprule\n & \\multicolumn{4}{c}{Terra} & \\multicolumn{4}{c}{Luna} \\\\\n"
            "\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nTask & " + head + " & " + head + " \\\\\n\\midrule\n"
            + "\n".join(r for r in rows if r) + "\n\\bottomrule\n\\end{tabular}\n")


def tab_tasks() -> str:
    tasks = {t["id"]: t for t in load_tasks()[1]}
    esc = lambda s: s.replace("%", "\\%").replace("&", "\\&").replace("_", "\\_").replace("°", "$^\\circ$")
    rows = []
    for name, ids in (("Single-surface", SIMPLE_TASKS), ("Multi-surface", COMPLEX_TASKS)):
        rows.append(f"\\multicolumn{{2}}{{l}}{{\\textit{{{name}}}}} \\\\")
        rows += ["\\texttt{" + esc(i) + "} & " + esc(tasks[i]["prompt"]) + " \\\\" for i in ids]
    return ("\\begin{tabular}{@{}lp{0.62\\linewidth}@{}}\n\\toprule\nTask & Instruction \\\\\n\\midrule\n"
            + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")


def trajectory(d: Data, task: str = "keynote_ms_fade", mk: str = "terra", rep: int = 0) -> str:
    out = []
    for s in ("s1", "s3"):
        rid = f"{task}__{s}__{mk}__r{rep}"
        run = next(r for r in d.runs if r["run_id"] == rid)
        steps = []
        for a in sorted((a for a in d.actions if a["run_id"] == rid and a.get("function")), key=lambda a: (a["step"], a["index"])):
            if a["function"] == "visit":
                steps.append("visit(" + json.dumps(a["args"]["target_funcs"]) + ")")
            else:
                arg = {k: v for k, v in (a.get("args") or {}).items() if k in ("text", "keys")}
                steps.append(f"{a['function']}({a.get('label') or ''}{(', ' + json.dumps(arg)) if arg else ''})")
        if s == "s1":  # the slide-number search: from the call after the last value edit to the last call naming it
            acts = [a for a in d.actions if a["run_id"] == rid]
            first = max(a["step"] for a in acts if a["function"] == "set_edit_text") + 1
            last = max(c["step"] for c in d.calls if c["run_id"] == rid and c["agent"] == "app"
                       and "slide number" in ((c.get("response") or {}).get("Thought") or "").lower().replace("-", " "))
            out.append(f"\\newcommand{{\\TrajSearchCalls}}{{{last - first + 1}}}\n"
                       f"\\newcommand{{\\TrajSearchFirst}}{{{first}}}\\newcommand{{\\TrajSearchLast}}{{{last}}}")
        out.append(f"% {rid}: {run['steps']} LLM calls, success={run['success']}\n"
                   f"\\newcommand{{\\Traj{ROMAN[s]}Calls}}{{{run['steps']}}}\n"
                   f"\\newcommand{{\\Traj{ROMAN[s]}Actions}}{{{len(steps)}}}\n"
                   f"\\begin{{TrajBox}}[label={{{LABEL[s]}: {run['steps']} LLM calls}}]\n" + "\n".join(steps) + "\n\\end{TrajBox}\n")
    return "\n".join(out)


# ---- figures -------------------------------------------------------------------------------------------
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                         "mathtext.fontset": "stix", "font.size": 8, "pdf.fonttype": 42, "axes.titlesize": 8.5})
    return plt


def _clean(ax, ylabel=""):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel, color=INK2)


def _bars(ax, groups: list[tuple[str, dict, dict]], ymax: float, labels: bool = False):
    """groups: (label, setting -> value, setting -> (lo, hi) or {}); vertical value labels when `labels`."""
    w = 0.2
    for j, (_, vals, cis) in enumerate(groups):
        for i, s in enumerate(SETTINGS):
            x = j + (i - 1.5) * w
            ax.bar(x, vals[s], w * 0.9, color=COLORS[s], label=LABEL[s] if j == 0 else None)
            if s in cis:
                lo, hi = cis[s]
                ax.plot([x, x], [lo, hi], color=INK, linewidth=0.7)
            if labels:
                ax.text(x, vals[s] + ymax * 0.015, f"{vals[s]:.1f}", ha="center", va="bottom", rotation=90,
                        fontsize=5.5, color=INK)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], color=INK)
    ax.set_ylim(0, ymax)


def fig_steps(D: dict[str, Data], out: Path):
    plt = _plt()
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.9, 2.15), gridspec_kw={"width_ratios": [4, 6]})
    groups = []
    for S, d in D.items():
        for mk, M in MODELS.items():
            tasks = common_tasks(d, mk)
            vals = {s: core(d, mk, s) for s in SETTINGS}
            cis = {s: boot_ci(list(per_task_core(d, mk, s, tasks).values())) for s in SETTINGS}
            groups.append((M, vals, cis))
    _bars(a, groups, 12)
    _clean(a, "Normalized core steps")
    for x, name in ((0.5, "Multi-surface"), (2.5, "Single-surface")):
        a.text(x, 11.3, name, ha="center", va="center", color=INK, fontsize=7.5, style="italic")
    a.axvline(1.5, color=INK2, linewidth=0.6, linestyle=(0, (3, 3)))
    a.set_title("(a) By suite (95% bootstrap CI over tasks)", loc="left", color=INK)
    d = D["Ms"]
    groups = [(app.capitalize(), {s: core(d, mk, s, app) for s in SETTINGS}, {})
              for mk, M in MODELS.items() for app in APPS]
    _bars(b, groups, 12, labels=True)
    _clean(b)
    for x, name in ((1, "Terra"), (4, "Luna")):
        b.text(x, 11.3, name, ha="center", va="center", color=INK, fontsize=7.5, style="italic")
    b.axvline(2.5, color=INK2, linewidth=0.6, linestyle=(0, (3, 3)))
    b.set_title("(b) Multi-surface tasks by app", loc="left", color=INK)
    h, l = a.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out / "fig_steps.pdf")
    plt.close(fig)


def fig_tokens(D: dict[str, Data], out: Path):
    plt = _plt()
    d = D["Ms"]
    fig, ax = plt.subplots(figsize=(3.25, 2.1))
    marker = {"terra": "o", "luna": "s"}
    for mk, M in MODELS.items():
        pts = {s: (mean([c["prompt_tokens"] for c in app_calls(d, mk, s)]) / 1000, core(d, mk, s)) for s in SETTINGS}
        other = {s: core(d, "luna" if mk == "terra" else "terra", s) for s in SETTINGS}
        for s, (x, y) in pts.items():
            ax.scatter(x, y, s=34, marker=marker[mk], color=COLORS[s], edgecolor="white", linewidth=0.8, zorder=3)
            left = s == "s2"  # S2 sits next to S3: label it on the left
            ax.annotate(f"S{s[1]} {M}", (x, y), xytext=(-6, -2.5) if left else (5, 3 if y >= other[s] else -9),
                        textcoords="offset points", ha="right" if left else "left", fontsize=6.5, color=INK)
        ax.annotate("", xy=pts["s4"], xytext=pts["s3"], arrowprops=dict(arrowstyle="->", color=INK2, lw=0.7,
                                                                         linestyle=(0, (3, 2)), shrinkA=4, shrinkB=4))
    ax.scatter([], [], marker="o", color=INK2, s=20, label="Terra")
    ax.scatter([], [], marker="s", color=INK2, s=20, label="Luna")
    ax.legend(frameon=False, loc="lower right", fontsize=6.5)
    _clean(ax, "Normalized core steps")
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_xlabel("Prompt tokens per AppAgent call (K)", color=INK2)
    ax.set_xlim(5, 36)
    ax.set_ylim(0, 8.5)
    fig.tight_layout()
    fig.savefig(out / "fig_tokens.pdf")
    plt.close(fig)


def fig_stability(out: Path):
    plt = _plt()
    rs = {(r["app"], r["condition"]): r for r in stability()}
    fig, axes = plt.subplots(1, 2, figsize=(3.25, 1.85), sharey=True)
    for ax, (title, f) in zip(axes, [("(a) Control IDs unchanged", lambda r: r["ids_unchanged"]),
                                     ("(b) Click paths replayed", lambda r: r["replay_ok"] / r["replay_n"])]):
        w = 0.27
        for j, app in enumerate(APPS):
            vals = [100 * f(rs[(app, cond)]) for cond in STAB]
            for i, (name, color) in enumerate(STAB.values()):
                ax.bar(j + (i - 1) * w, vals[i], w * 0.9, color=color, label=name if j == 0 else None)
            shared = vals[0] == vals[1]  # one label over two equal bars
            for i, v in enumerate(vals):
                if not (shared and i == 1):
                    x = j + (i - 1) * w + (w / 2 if shared and i == 0 else 0)
                    ax.text(x, v + 2, f"{v:.0f}", ha="center", va="bottom", fontsize=5.5, color=INK)
        ax.set_xticks(range(3), [a.capitalize() for a in APPS], color=INK, fontsize=7)
        _clean(ax, "Percent" if ax is axes[0] else "")
        ax.set_ylim(0, 112)
        ax.set_title(title, loc="left", color=INK, fontsize=7.5)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, -0.03))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(out / "fig_stability.pdf")
    plt.close(fig)


def write(out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    D = {S: Data([sweep], ROOT_DIR / "topologies") for S, sweep in SUITES.items()}
    lines = ["% Generated by `python -m macdmi.eval.report` from results/final, topologies/ and stability/. Do not edit."]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros(D)]
    traj = trajectory(D["Ms"]).split("\n")  # its \\newcommand lines go to numbers.tex, used before the appendix
    lines += [x for x in traj if x.startswith("\\newcommand")]
    (out / "numbers.tex").write_text("\n".join(lines) + "\n")
    (out / "tab_main.tex").write_text(tab_main(D))
    (out / "tab_build.tex").write_text(tab_build())
    (out / "tab_pertask.tex").write_text(tab_pertask(D))
    (out / "tab_tasks.tex").write_text(tab_tasks())
    (out / "traj_fade.tex").write_text("\n".join(x for x in traj if not x.startswith("\\newcommand")))
    fig_steps(D, out)
    fig_tokens(D, out)
    fig_stability(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT_DIR / "paper" / "report" / "generated"))
    print(write(Path(ap.parse_args().out)))


if __name__ == "__main__":
    main()
