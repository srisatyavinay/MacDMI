"""Poster figures (PNG, poster-scale type) for paper/poster/macdmi_poster_final.pptx, computed from the logged
data with the same Data and definitions as macdmi.eval.analysis. Also prints every number the poster text quotes.

    PYTHONPATH=src .venv/bin/python paper/poster/poster_figures.py     # -> paper/poster/figures/
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from macdmi.eval.analysis import COLORS, DMI, GUI_FUNCS, INK, INK2, GRID, MODEL_NAMES, Data, mean, normalized_core_steps, summary
from macdmi.eval.paper_outputs import APP_NAME, APPS, CONDS, _app_calls, app_core, stability_results

OUT = Path(__file__).resolve().parent / "figures"
TOPO = Path(__file__).resolve().parents[2] / "topologies"
LABEL = {"s1": "S1 GUI-only", "s2": "S2 GUI + map", "s3": "S3 GUI+DMI", "s4": "S4 GUI+DMI, retrieved"}
MODEL = {"terra": "Terra", "luna": "Luna"}
MARK = {"terra": "o", "luna": "s"}
POINT_LABEL = {("terra", "s1"): (0.9, 0.35), ("luna", "s1"): (0.9, -0.4), ("terra", "s2"): (-1.0, 0),
               ("luna", "s2"): (0.9, 0.35), ("terra", "s3"): (0.9, -0.4), ("luna", "s3"): (0.9, 0),
               ("terra", "s4"): (0.9, -0.4), ("luna", "s4"): (0.9, 0.35)}
COND_COLORS = {"relaunch": "#00274c", "resize": "#8fa3bf", "language": "#d1495b"}
plt.rcParams.update({"font.family": "Gill Sans", "font.size": 23, "axes.titlesize": 24, "axes.labelsize": 23})


def _style(ax, grid="y"):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK2)
    ax.tick_params(colors=INK, length=0, pad=6)
    ax.grid(True, axis=grid, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def fig_depth(ncs: dict, path: Path):
    """Normalized core steps per interface: multi-surface vs single-surface tasks, both models."""
    groups = [(suite, m) for suite in ("complex", "simple") for m in ("terra", "luna")]
    fig, ax = plt.subplots(figsize=(8.8, 5.6), dpi=200)
    width = 0.2
    for i, s in enumerate(LABEL):
        for j, (suite, m) in enumerate(groups):
            v = ncs[suite][m][s]
            x = j + (i - 1.5) * width
            ax.bar(x, v, width * 0.9, color=COLORS[s], label=LABEL[s] if j == 0 else None)
            ax.text(x, v + 0.08, f"{v:.1f}", ha="center", va="bottom", fontsize=18, color=INK)
    ax.set_xticks(range(len(groups)), [f"{MODEL[m]}\n({len(ncs[suite][m]['tasks'])} tasks)" for suite, m in groups])
    for x, text in ((0.5, "Multi-surface tasks"), (2.5, "Single-surface tasks")):
        ax.text(x, 8.75, text, ha="center", fontsize=23, color=INK, weight="bold")
    ax.axvline(1.5, color=INK2, linewidth=1, linestyle=(0, (4, 4)))
    ax.set_ylim(0, 9.4)
    ax.set_ylabel("Core calls per task", color=INK)
    ax.set_title("(a) DMI's gain follows navigation depth", loc="left", weight="bold", pad=14)
    _style(ax)
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=22)
    fig.tight_layout()
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def fig_prompt_vs_steps(d: Data, ncs: dict, path: Path):
    """Multi-surface tasks: prompt tokens per AppAgent call (x) against normalized core steps (y)."""
    by = _app_calls(d)
    fig, ax = plt.subplots(figsize=(8.8, 5.6), dpi=200)
    for m in ("terra", "luna"):
        pts = {s: (mean([c["prompt_tokens"] for c in by[(m, s)]]) / 1000, ncs[m][s]) for s in LABEL}
        ax.annotate("", xy=pts["s4"], xytext=pts["s3"], arrowprops=dict(
            arrowstyle="-|>", color=INK2, lw=1.5, linestyle=(0, (4, 3)), shrinkA=12, shrinkB=12))
        for s, (x, y) in pts.items():
            ax.scatter(x, y, s=260, marker=MARK[m], color=COLORS[s], edgecolor="white", linewidth=1.5, zorder=3)
            dx, dy = POINT_LABEL[(m, s)]
            ax.text(x + dx, y + dy, f"{s.upper()} {MODEL[m]}", fontsize=21, color=INK, va="center",
                    ha="right" if dx < 0 else "left")
    ax.annotate("", xy=(4.5, 2.4), xytext=(4.5, 7.6), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.5))
    ax.text(5.1, 2.6, "better", rotation=90, fontsize=21, color=INK2, va="bottom")
    ax.set_xlim(3, 38)
    ax.set_ylim(0, 8.2)
    ax.text(6.5, 0.35, "Multi-surface tasks", ha="left", fontsize=21, color=INK2)
    ax.set_xlabel("Prompt tokens per AppAgent call (K)", color=INK)
    ax.set_ylabel("Core LLM calls per task", color=INK)
    ax.set_title("(b) Retrieval: most of the gain, 1/3 of the prompt", loc="left", weight="bold", pad=14)
    _style(ax, grid="both")
    for m in ("terra", "luna"):
        ax.scatter([], [], s=200, marker=MARK[m], color=INK2, label=MODEL_NAMES[m].split(" (")[0])
    ax.legend(frameon=False, loc="lower right", fontsize=21)
    fig.tight_layout()
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def fig_stability(path: Path):
    res = {(r["app"], r["condition"]): r for r in stability_results()}
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.4), dpi=200, sharey=True)
    panels = [("(a) Control IDs unchanged", lambda r: r["ids_unchanged"]),
              ("(b) Routes that work from a fresh start", lambda r: r["replay_ok"] / r["replay_n"])]
    for ax, (title, f) in zip(axes, panels):
        for j, a in enumerate(APPS):
            bars = [(j + (i - 1) * 0.27, round(100 * f(res[(a, c)]))) for i, c in enumerate(CONDS)]
            for (x, v), c in zip(bars, CONDS):
                ax.bar(x, v, 0.25, color=COND_COLORS[c], label=c if j == 0 else None)
            labels = [[bars[0]]]  # adjacent equal values share one centred label
            for b in bars[1:]:
                (labels[-1].append(b) if b[1] == labels[-1][-1][1] else labels.append([b]))
            for grp in labels:
                ax.text(mean([x for x, _ in grp]), grp[0][1] + 1.5, f"{grp[0][1]}", ha="center", va="bottom",
                        fontsize=22, color=INK)
        ax.set_xticks(range(len(APPS)), [APP_NAME[a] for a in APPS])
        ax.set_ylim(0, 118)
        ax.set_yticks([0, 50, 100])
        _style(ax)
        ax.set_title(title, loc="left", color=INK, fontsize=23)
    axes[0].set_ylabel("Percent", color=INK)
    h, _ = axes[0].get_legend_handles_labels()
    fig.legend(h, ["relaunch", "window resize", "French UI"], frameon=False, ncol=3, loc="lower center", fontsize=22)
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.savefig(path, facecolor="white", bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)


def quoted_numbers(ds: dict, ncs: dict):
    """The numbers the poster text quotes."""
    for suite, d in ds.items():
        print(f"== {suite}")
        for m in ("terra", "luna"):
            sm = {s: summary(d.groups[(m, s)]) for s in LABEL}
            print(f"{m}: success " + ", ".join(f"{s} {x['succ']}/{x['n']}" for s, x in sm.items()))
            print(f"{m}: steps " + ", ".join(f"{s} {x['steps']:.2f}" for s, x in sm.items()),
                  f"(S3 {sm['s3']['steps'] / sm['s1']['steps'] - 1:+.1%})")
            print(f"{m}: cost/succ " + ", ".join(f"{s} ${x['cost']:.4f}" for s, x in sm.items()))
            c = ncs[suite][m]
            print(f"{m}: core " + ", ".join(f"{s} {c[s]:.2f} ({c[s] / c['s1'] - 1:+.0%})" for s in LABEL))
            ok = {s: [r for r in d.groups[(m, s)] if r.get("success")] for s in DMI}
            print(f"{m}: one-shot " + ", ".join(f"{s} {sum(r['steps'] == 4 for r in v)}/{len(v)}" for s, v in ok.items()))
        by = _app_calls(d)
        print("prompt tok/call " + ", ".join(f"{m}/{s} {mean([c['prompt_tokens'] for c in by[(m, s)]]):.0f}"
                                            for m in ("terra", "luna") for s in LABEL))
        print("terra core per app", {a: {s: round(x[s], 2) for s in LABEL} for (m, a), x in app_core(d).items() if m == "terra"})
        runs = {r["run_id"]: r["setting"] for r in d.runs}
        acts = [a for a in d.actions if runs.get(a["run_id"]) in DMI and a.get("function")]
        cmds = [c for a in acts if a["function"] == "visit" for c in (a.get("result") or {}).get("results", [])]
        print(f"GUI actions in S3/S4: {sum(a['function'] in GUI_FUNCS for a in acts)}/{len(acts)};",
              f"visit commands ok: {sum(bool(c.get('ok')) for c in cmds)}/{len(cmds)}")
        print("failures:", sorted(r["run_id"] for r in d.runs if not r.get("success")))


def main():
    OUT.mkdir(exist_ok=True)
    ds = {suite: Data([f"final/{suite}"], TOPO) for suite in ("complex", "simple")}
    ncs = {suite: normalized_core_steps(d) for suite, d in ds.items()}
    fig_depth(ncs, OUT / "steps_by_depth.png")
    fig_prompt_vs_steps(ds["complex"], ncs["complex"], OUT / "prompt_vs_steps.png")
    fig_stability(OUT / "stability.png")
    quoted_numbers(ds, ncs)


if __name__ == "__main__":
    main()
