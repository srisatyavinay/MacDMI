"""Demo video: one task run live in S1-S4 (recorded by record_demo.sh), with a slide before each setting, a
caption panel on each recording, a results slide after it, a 4-way comparison, and the final-round results from
the poster. Every run number is read from the demo sweep's logs; the final-round means come from final/complex;
the overall-results slides quote the poster (paper/poster/macdmi_poster_final.pdf) and use its figures.

    PYTHONPATH=src .venv/bin/python paper/video/make_video.py demo/keynote_fade
    -> results/<sweep>/video/build/{slides,panels,parts}/ and results/<sweep>/video/macdmi_demo.mp4
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

from macdmi.eval.analysis import COLORS, INK, INK2
from macdmi.eval.tasks import ROOT_DIR, load_tasks

W, H, FPS = 1920, 1080, 30
NAVY, MAIZE, PAPER, GREY, GREEN, RED = "#00274c", "#ffcb05", "#f4f6f9", "#5b6b7f", "#00875a", "#c62828"
GILL = "/System/Library/Fonts/Supplemental/GillSans.ttc"
FACES = {"regular": (GILL, 0), "bold": (GILL, 1), "italic": (GILL, 2), "semibold": (GILL, 4), "light": (GILL, 7),
         "mono": ("/System/Library/Fonts/Menlo.ttc", 0)}
LABEL = {"s1": "S1 · GUI-only", "s2": "S2 · GUI + map", "s3": "S3 · GUI + DMI", "s4": "S4 · GUI + DMI, retrieved slice"}
SPEED = {"setup": 6.0, "s1": 4.0, "s2": 2.0, "s3": 2.0, "s4": 2.0}
POSTER = ROOT_DIR / "paper" / "poster"
REF_SWEEP = "final/complex"
MAP_ANCHOR = "ShowSlideNumbersonAllSlides"  # in the Slide menu: the map excerpt shown on the S2/S3 slides
SCREEN_W, SCREEN_Y, PANEL_X = 1440, 112, 1460  # recording scaled to 1440 wide below the header; caption panel right


def font(size: int, face: str = "regular") -> ImageFont.FreeTypeFont:
    path, index = FACES[face]
    return ImageFont.truetype(path, size, index=index)


def jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


# ---------------------------------------------------------------- drawing

MARKS = {"✓": GREEN, "✗": RED}  # glyphs Gill Sans lacks: drawn in Arial Unicode (marks coloured)
SYMBOL_FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"


def draw_line(d: ImageDraw.ImageDraw, xy, s: str, f: ImageFont.FreeTypeFont, fill):
    x, y = xy
    sym = ImageFont.truetype(SYMBOL_FONT, f.size)
    for part in re.split(r"([→✓✗])", s):
        face, colour = (sym, MARKS.get(part, fill)) if part in ("→", "✓", "✗") else (f, fill)
        d.text((x, y + (f.size * 0.08 if face is sym else 0)), part, font=face, fill=colour)
        x += d.textlength(part, font=face)


def text(d: ImageDraw.ImageDraw, xy, s: str, size: int, width: int, face="regular", fill=INK, gap=1.28) -> int:
    """Draw `s` wrapped to `width` px; paragraphs split on newlines, a leading '• ' hangs. Returns the next y."""
    f, (x, y) = font(size, face), xy
    for para in s.split("\n"):
        bullet = para.startswith("• ")
        indent = d.textlength("• ", font=f) if bullet else 0
        words, line, first = para.split(" "), "", True
        lines = []
        for w in words:
            trial = (line + " " + w).strip()
            if d.textlength(trial, font=f) > width - (0 if first else indent) and line:
                lines.append((line, first))
                line, first = w, False
            else:
                line = trial
        lines.append((line, first))
        for ln, is_first in lines:
            draw_line(d, (x + (0 if is_first or not bullet else indent), y), ln, f, fill)
            y += int(size * gap)
        y += int(size * 0.35)
    return y


def slide(title: str, kicker: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 150], fill=NAVY)
    d.rectangle([0, 150, W, 158], fill=MAIZE)
    if kicker:
        d.text((90, 28), kicker.upper(), font=font(28, "semibold"), fill=MAIZE)
    d.text((90, 62 if kicker else 45), title, font=font(60, "semibold"), fill="white")
    d.text((90, H - 52), "MacDMI · Declarative Model Interfaces for LLM Agents on macOS · CSE 585, University of Michigan",
           font=font(22), fill=GREY)
    return img, d


def paste(img: Image.Image, src, box, border=True) -> tuple[int, int, int, int]:
    """Fit `src` (path or image) into box (x, y, w, h), centred; returns the pasted rectangle."""
    im = Image.open(src).convert("RGB") if not isinstance(src, Image.Image) else src
    x, y, w, h = box
    s = min(w / im.width, h / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    px, py = x + (w - im.width) // 2, y + (h - im.height) // 2
    img.paste(im, (px, py))
    if border:
        ImageDraw.Draw(img).rectangle([px - 1, py - 1, px + im.width, py + im.height], outline="#c5ccd6", width=2)
    return px, py, im.width, im.height


def tile(d, x, y, w, big: str, small: str, color=NAVY):
    d.rounded_rectangle([x, y, x + w, y + 170], 18, fill=PAPER)
    f, sym = font(64, "semibold"), ImageFont.truetype(SYMBOL_FONT, 64)
    bw = sum(d.textlength(p, font=sym if p == "→" else f) for p in re.split("(→)", big))
    draw_line(d, (x + (w - bw) / 2, y + 22), big, f, color)
    f2 = font(26)
    for i, ln in enumerate(textwrap.wrap(small, 30)):
        lw = sum(d.textlength(p, font=ImageFont.truetype(SYMBOL_FONT, 26) if p == "→" else f2)
                 for p in re.split("(→)", ln))
        draw_line(d, (x + (w - lw) / 2, y + 102 + i * 30), ln, f2, GREY)


def chip(d, xy, s: str, color: str, size=30):
    f = font(size, "semibold")
    x, y = xy
    w = d.textlength(s, font=f)
    d.rounded_rectangle([x, y, x + w + 36, y + size + 22], 12, fill=color)
    d.text((x + 18, y + 9), s, font=f, fill="white")
    return x + w + 36


# ---------------------------------------------------------------- data

class Demo:
    def __init__(self, sweep: str):
        self.out = ROOT_DIR / "results" / sweep
        self.env = json.loads((self.out / "env.json").read_text())
        self.runs = {r["setting"]: r for r in jsonl(self.out / "runs.jsonl") if not r.get("excluded")}
        self.calls = jsonl(self.out / "calls.jsonl")
        self.actions = jsonl(self.out / "actions.jsonl")
        self.retrievals = jsonl(self.out / "retrievals.jsonl")
        self.task_id = next(iter(self.runs.values()))["task"]
        self.task = next(t for t in load_tasks()[1] if t["id"] == self.task_id)
        ref = [r for r in jsonl(ROOT_DIR / "results" / REF_SWEEP / "runs.jsonl")
               if r["task"] == self.task_id and r["model_key"] == "terra" and not r.get("excluded")]
        self.ref = {s: [r for r in ref if r["setting"] == s] for s in LABEL}

    def rcalls(self, s):
        return sorted((c for c in self.calls if c["run_id"] == self.runs[s]["run_id"]), key=lambda c: c["step"])

    def app_prompt(self, s):
        return mean(c["prompt_tokens"] for c in self.rcalls(s) if c["agent"] == "app")

    def run_dir(self, s):
        return self.out / "runs" / self.runs[s]["run_id"]


def fmt_action(a: dict) -> str:
    f, args = a["function"], a.get("args") or {}
    ok = "✓" if a.get("ok") else "✗"
    if f == "visit" and not a.get("ok"):
        ids = [f"#{t.get('id')}" + (f" = {t['text']}" if t.get("text") else "") for t in args.get("target_funcs", [])]
        bad = next((r for r in (a.get("result") or {}).get("results", []) if not r.get("ok")), None)
        why = (bad or {}).get("error", {}).get("message") or (a.get("error") or {}).get("code", "")
        return f"✗ visit → {', '.join(ids)}: failed at #{(bad or {}).get('id')} ({why})"
    if f == "visit":
        names = [r.get("name") or str(r.get("id")) for r in (a.get("result") or {}).get("results", [])]
        vals = [t.get("text") for t in args.get("target_funcs", [])]
        shown = [n + (f" = {v}" if v else "") for n, v in zip(names, vals + [None] * len(names))] or \
                [str(t.get("id")) for t in args.get("target_funcs", [])]
        return f"{ok} visit → " + ", ".join(shown)
    if f == "search_controls":
        return f"{ok} search_controls(\"{args.get('query', '')}\")"
    label = a.get("label") or ""
    clicked = (a.get("result") or {}).get("clicked")
    target = f" [{label}{': ' + clicked if clicked else ''}]" if label else ""
    if f == "set_edit_text":
        return f"{ok} set text{target} = \"{args.get('text')}\""
    if f in ("keyboard_input", "type_text"):
        return f"{ok} {'keys' if f == 'keyboard_input' else 'type'}: {args.get('keys') or args.get('text')}"
    return f"{ok} {f.replace('_input', '')}{target}"


# ---------------------------------------------------------------- slides

def slide_title(demo, out):
    img, d = slide("", "")
    d.rectangle([0, 0, W, H], fill=NAVY)
    d.rectangle([0, 700, W, 708], fill=MAIZE)
    d.text((120, 260), "MacDMI", font=font(130, "semibold"), fill="white")
    d.text((120, 420), "Declarative Model Interfaces for LLM Agents on macOS", font=font(56), fill="white")
    d.text((120, 520), "Demo: one Keynote task, one model, four interfaces", font=font(44, "italic"), fill=MAIZE)
    d.text((120, 760), "Sri Satya Vinay Venneti  |  Aiden Dsouza  |  Samir Khanna  |  Arshdeep Singh Bhatia",
           font=font(38), fill="white")
    d.text((120, 820), "CSE 585 · University of Michigan", font=font(32), fill="#c5ccd6")
    img.save(out)


def slide_task(demo, out):
    img, d = slide("The task", "Keynote · multi-surface task")
    d.rounded_rectangle([90, 200, W - 90, 330], 18, fill=PAPER)
    text(d, (130, 222), f"“{demo.task['prompt']}”", 40, W - 260, "italic", NAVY)
    shot = demo.run_dir("s1") / "step01_raw.png"
    paste(img, shot if shot.exists() else sorted(demo.run_dir("s1").glob("step*_raw.png"))[0], (90, 370, 1020, 600))
    d.text((90, 985), "Start state: the test document, built by AppleScript, with the shape “Milestones” selected",
           font=font(24, "italic"), fill=GREY)
    y = text(d, (1170, 380), "Four changes, on different surfaces of Keynote (inspector tabs, menus), none of them "
             "visible on the starting screen.", 30, 660, fill=INK)
    y = text(d, (1170, y + 10), "Success is checked by AppleScript after the run, not taken from the agent's claim:",
             30, 660, "semibold", NAVY)
    for c in demo.task["check"]:
        y = text(d, (1170, y), f"• {c['script']} = {c['expect']}", 28, 660, "regular")
    img.save(out)


def slide_setup(demo, out):
    m = demo.env["models"]["terra"]
    img, d = slide("Experiment configuration", "Same in all four runs")
    left = (f"• Model: GPT-6.1 Terra ({m['model']}), reasoning effort {m['effort']}\n"
            f"• Served through OpenRouter, provider pinned ({m['provider']}), no fallbacks\n"
            "• Agent: UFO2-style HostAgent + AppAgent, prompt v2, at most 30 LLM calls\n"
            "• Every call: a screenshot of the Keynote window plus its control list, from macOS Accessibility")
    right = (f"• macOS {demo.env['macos']}, Keynote {demo.env['apps']['Keynote']}\n"
             "• Before each run: quit and relaunch Keynote, rebuild the document with AppleScript, select the shape\n"
             "• One live run per interface here; the final round ran this task twice per interface\n"
             "• Only the interface changes between S1, S2, S3 and S4")
    text(d, (90, 220), "Model and agent", 40, 800, "semibold", NAVY)
    text(d, (90, 290), left, 32, 820)
    text(d, (1000, 220), "Environment", 40, 800, "semibold", NAVY)
    text(d, (1000, 290), right, 32, 820)
    x = 90
    for s in LABEL:
        x = chip(d, (x, 820), LABEL[s], COLORS[s], 30) + 24
    img.save(out)


CONFIG = {
    "s1": ("The baseline: the agent clicks its own way through the app.",
           "• Sees: the screenshot with numbered control labels, and the control list (names, types, values)\n"
           "• Acts with GUI primitives: click, set text, type, keys, scroll, drag\n"
           "• Knows nothing about where a control is hidden: it opens tabs and menus and looks"),
    "s2": ("S1 plus the app's navigation map, as text in the prompt.",
           "• The map is crawled offline once per app: which menu or tab leads to which control\n"
           "• The agent can plan the route, but still clicks every step itself\n"
           "• Cost: the whole map is in every AppAgent prompt"),
    "s3": ("S2 plus DMI: the agent declares the target, code does the navigation.",
           "• visit(ids) names the controls to reach (and values to set); the executor walks menus and tabs "
           "through Accessibility, with retries and fuzzy matching\n"
           "• GUI primitives stay available for anything the map lacks\n"
           "• Cost: the whole map is still in every AppAgent prompt"),
    "s4": ("S3, but the map is replaced by a retrieved slice (our extension).",
           "• For each sub-task, the top 20 controls are retrieved from the map (embeddings + BM25) and shown "
           "with their routes\n"
           "• The agent can search_controls for more, then visit them as in S3\n"
           "• Cost: a much smaller prompt"),
}


def config_visual(demo, s) -> Image.Image | str:
    """The real input that makes this setting different, from this run's logs."""
    rd = demo.run_dir(s)
    if s == "s1":
        shots = sorted(rd.glob("step*_annotated.png"))
        return shots[1] if len(shots) > 1 else shots[0]
    if s in ("s2", "s3"):
        prompt = next(rd.glob("call02_app.prompt.txt")).read_text()
        i = max(prompt.find(MAP_ANCHOR), 0)
        snippet = "\n".join(textwrap.wrap(prompt[max(i - 160, 0):i + 400], 72)[:9])
        head = "From the AppAgent prompt: part of the navigation map (name_id[children])"
        if s == "s3":
            v = next((a for a in demo.actions if a["run_id"] == demo.runs[s]["run_id"] and a["function"] == "visit" and a["ok"]), None)
            if v:
                return text_card(head, snippet, "One visit call from this run", fmt_action(v))
        return text_card(head, snippet)
    q = next((q for q in demo.retrievals if q["run_id"] == demo.runs[s]["run_id"]), None)
    from macdmi.runtime.executor import Topology
    from macdmi.runtime.retrieve import Retriever
    from macdmi.model.build import load_config
    r = Retriever.__new__(Retriever)
    r.topo = Topology.load(ROOT_DIR / "topologies" / demo.task["app"] / load_config(demo.task["app"])["version"])
    hits = "\n".join(r.render(i) for i, _ in (q["hits"] if q else [])[:7])
    return text_card(f"Top hits for: “{textwrap.shorten(q['query'], 52, placeholder='…')}”" if q
                     else "No retrieval logged", hits)


def text_card(head: str, body: str, head2: str = "", body2: str = "") -> Image.Image:
    img = Image.new("RGB", (1000, 640), "#0f1b2d")
    d = ImageDraw.Draw(img)
    d.text((28, 22), head, font=font(26, "semibold"), fill=MAIZE)
    y = 72
    for ln in body.splitlines():
        for part in textwrap.wrap(ln, 72) or [""]:
            d.text((28, y), part, font=font(19, "mono"), fill="#e6edf5")
            y += 27
    if head2:
        y += 18
        d.text((28, y), head2, font=font(26, "semibold"), fill=MAIZE)
        y += 44
        for part in textwrap.wrap(body2, 70):
            d.text((28, y), part, font=font(21, "mono"), fill="#9be7c4")
            y += 29
    return img.crop((0, 0, 1000, max(min(y + 24, 640), 200)))


def slide_config(demo, s, out):
    img, d = slide(LABEL[s], f"Interface {s[1]} of 4")
    d.rectangle([0, 150, 18, H], fill=COLORS[s])
    lead, bullets = CONFIG[s]
    y = text(d, (90, 200), lead, 38, 1700, "semibold", NAVY)
    text(d, (90, y + 10), bullets, 30, 760)
    paste(img, config_visual(demo, s), (900, y + 10, 930, H - 120 - y))
    tok = demo.app_prompt(s)
    chip(d, (90, H - 140), f"Prompt per AppAgent call in this run: {tok / 1000:.1f}K tokens", COLORS[s], 28)
    img.save(out)


def slide_result(demo, s, out):
    r, ref = demo.runs[s], demo.ref[s]
    img, d = slide(f"{LABEL[s]}: result", "This run")
    d.rectangle([0, 150, 18, H], fill=COLORS[s])
    chip(d, (90, 200), "SUCCESS" if r["success"] else "FAILURE", GREEN if r["success"] else RED, 40)
    d.text((330, 212), f"checker: {sum(bool(c.get('ok')) for c in r['check'])}/{len(r['check'])} checks pass", font=font(32), fill=INK)
    tiles = [(f"{r['llm_calls']}", f"LLM calls ({r['core_steps']} core, after the fixed 3)"),
             (f"{r['agent_seconds']:.0f} s", f"agent time (LLM {r['llm_s']:.0f} s)"),
             (f"{r['prompt_tokens'] / 1000:.0f}K", f"prompt tokens ({r['completion_tokens'] / 1000:.1f}K out)"),
             (f"${r['cost']:.3f}", "API cost")]
    for i, (big, small) in enumerate(tiles):
        tile(d, 90 + i * 440, 320, 410, big, small, COLORS[s] if i == 0 else NAVY)
    if ref:
        d.text((90, 540), f"Final round, same task and model ({len(ref)} runs, mean): "
               f"{mean(x['llm_calls'] for x in ref):.1f} calls · {mean(x['agent_seconds'] for x in ref):.0f} s · "
               f"{mean(x['prompt_tokens'] for x in ref) / 1000:.0f}K prompt tokens · ${mean(x['cost'] for x in ref):.3f}"
               f" · {sum(bool(x['success']) for x in ref)}/{len(ref)} solved", font=font(30), fill=GREY)
    y = 610
    d.text((90, y), "Checker (AppleScript)", font=font(32, "semibold"), fill=NAVY)
    for c in r["check"]:
        y += 48
        draw_line(d, (110, y), f"{'✓' if c.get('ok') else '✗'} {c['script']}: expected {c['expect']}, observed {c['observed']}",
             font(30), INK)
    img.save(out)


def slide_compare(demo, out, build: Path):
    plt.rcParams.update({"font.family": "Gill Sans", "font.size": 20})
    ss = [s for s in LABEL if s in demo.runs]
    metrics = [("llm_calls", "LLM calls", 1), ("agent_seconds", "Agent time (s)", 1),
               ("prompt_tokens", "Prompt tokens (K)", 1000), ("cost", "Cost ($)", 1)]
    fig, axes = plt.subplots(1, 4, figsize=(17.5, 6.2), dpi=110)
    for ax, (k, name, div) in zip(axes, metrics):
        vals = [demo.runs[s][k] / div for s in ss]
        ax.bar(range(len(ss)), vals, 0.7, color=[COLORS[s] for s in ss])
        for i, v in enumerate(vals):
            ax.text(i, v, f"{v:.3f}" if k == "cost" else f"{v:.0f}", ha="center", va="bottom", fontsize=18, color=INK)
        refm = [mean(x[k] for x in demo.ref[s]) / div for s in ss]
        ax.scatter(range(len(ss)), refm, marker="D", s=70, color=INK, zorder=3, label="final-round mean (2 runs)")
        ax.set_xticks(range(len(ss)), [s.upper() for s in ss])
        ax.set_title(name, loc="left", weight="bold")
        ax.margins(y=0.15)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.grid(True, axis="y", color="#e5e9ef")
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, loc="upper right", fontsize=16)
    fig.tight_layout()
    fig.savefig(build / "compare.png")
    plt.close(fig)
    img, d = slide("Same task, four interfaces", "Comparison")
    paste(img, build / "compare.png", (60, 190, 1800, 640), border=False)
    calls = ", ".join(f"{x.upper()} {demo.runs[x]['llm_calls']}" for x in ss)
    note = f"Bars: this demo's runs (LLM calls: {calls}). Diamonds: the final round's mean on the same task (2 runs each)."
    y = text(d, (90, 850), note, 28, 1740)
    for x in ss:
        bad = [a for a in demo.actions if a["run_id"] == demo.runs[x]["run_id"] and a["function"] == "visit"
               and not a["ok"]]
        if bad:
            y = text(d, (90, y), f"{x.upper()}: {len(bad)} visit call(s) failed in the executor ({fmt_action(bad[0])[2:]}); "
                     "the agent finished with GUI actions, which cost extra calls.", 26, 1740, "italic", GREY)
    img.save(out)


RESULTS = [  # the poster's own text (paper/poster/macdmi_poster_final.pdf), one point per slide
    ("The problem", "Why", None,
     "• GUI agents spend an LLM call on every menu click, and each call can fail. Bolding a word takes 4 calls: "
     "Format → Font → Bold → click\n"
     "• DMI (EuroSys '26) lets the agent declare the target instead, but only on Windows\n"
     "• On Windows, DMI raised Office tasks solved from 44% to 74%, with 43.5% fewer LLM calls\n"
     "• MacDMI ports DMI to macOS Accessibility (AXUIElement)"),
    ("How MacDMI works", "Solution", None,
     "• Offline, once per app: set up a test document → crawl menus and panels → build a navigation map → "
     "compress it to the key paths. Crawl: 35–74 min per app, 9–12 config items per app\n"
     "• Online, every step: the agent declares “go to Bold” → code walks the navigation map → clicks buttons, "
     "sets values\n"
     "• Open-source MCP server with 11 tools\n"
     "• S4 (ours): retrieves a ~0.7K-token slice of the map instead of the whole map"),
    ("iWork-mini: our benchmark", "Setup", None,
     "• 30 tasks in Pages, Numbers and Keynote, 18 of them multi-surface (3–4 changes across 2+ surfaces)\n"
     "• 4 interfaces (S1–S4) × 2 models (GPT-6.1 Terra, GPT-6 Luna) × 2 repeats = 480 runs\n"
     "• AppleScript builds and checks every document\n"
     "• Near-100% success everywhere (Terra 240/240 runs, Luna 233/240), so we compare efficiency"),
    ("Multi-surface tasks, GPT-6.1 Terra", "Headline results", "tiles", ""),
    ("DMI's gain follows navigation depth", "Result (a)", POSTER / "figures" / "steps_by_depth.png",
     "• Depth decides: −59% core steps across surfaces, −9% on one\n"
     "• The map alone (S2) helps Terra (−32%), not Luna (−3%)"),
    ("Retrieval: most of the gain, 1/3 of the prompt", "Result (b)", POSTER / "figures" / "prompt_vs_steps.png",
     "• Retrieval suffices: −50% vs −59% for Terra, and better than the full map for Luna\n"
     "• Keynote gains most: one task fell from 27 calls to 5 (this demo's task)"),
    ("Stability and failures", "RQ1 and RQ3", POSTER / "figures" / "stability.png",
     "• Right control, wrong route: IDs survive a relaunch, but only 60–75% of stored routes work from a fresh "
     "start\n"
     "• 7 failures, all Luna: mostly wrong judgments without DMI. With DMI, Keynote ignored a typed value\n"
     "• 444/466 declared targets reached; 17% of Terra S3 runs done in one step"),
    ("Next steps and takeaway", "Outlook", None,
     "• Add fonts and colors to the navigation map, as our approach retrieves a slice of it\n"
     "• Declare states (“Bold on”), set and checked in one call\n"
     "• Extend to the Apple apps in macOSWorld and MacAgentBench, and run existing agents there with and "
     "without DMI\n"
     "• Takeaway: DMI works on macOS, and its gain grows with navigation depth"),
]


def slide_results(i, title, kicker, fig, body, out):
    img, d = slide(title, kicker)
    if fig == "tiles":
        for j, (big, small) in enumerate([("−42%", "LLM calls, GUI → DMI"), ("7.2→2.9", "core steps per task"),
                                          ("−28%", "cost per solved task"),
                                          ("31K→11K", "prompt tokens per call: full map → slice")]):
            tile(d, 90 + j * 440, 330, 410, big, small)
        text(d, (90, 600), "S1 GUI-only vs S3 GUI+DMI on the 18 multi-surface tasks; prompt tokens: S3's full map vs "
             "S4's retrieved slice.", 32, 1700, fill=GREY)
    elif fig:
        paste(img, fig, (90, 200, 1040, 800), border=False)
        text(d, (1180, 230), body, 32, 660)
    else:
        text(d, (90, 230), body, 36, 1650)
    img.save(out)


def slide_end(out):
    img, d = slide("", "")
    d.rectangle([0, 0, W, H], fill=NAVY)
    d.text((120, 380), "Thank you", font=font(110, "semibold"), fill="white")
    d.text((120, 540), "github.com/srisatyavinay/cse585_project", font=font(44), fill=MAIZE)
    d.text((120, 620), "Every prompt and screenshot of this demo: results/demo/keynote_fade/WALKTHROUGH.md",
           font=font(32), fill="#c5ccd6")
    img.save(out)


# ---------------------------------------------------------------- clips

def panel(lines: list[tuple[str, int, str, str]], footer: str, color: str) -> Image.Image:
    img = Image.new("RGB", (W - PANEL_X - 20, 936), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 8], fill=color)
    y = 26
    for s, size, face, fill in lines:
        y = text(d, (22, y), s, size, img.width - 44, face, fill, gap=1.22)
        if y > 840:
            break
    d.rectangle([0, 860, img.width, 936], fill=NAVY)
    d.text((22, 880), footer, font=font(24, "semibold"), fill="white")
    return img


def clip_events(demo, s, t0: float) -> list[tuple[float, Image.Image]]:
    """(time in the recording, panel) for the setup and each call's send and reply."""
    r, col = demo.runs[s], COLORS[s]
    rid, rd = r["run_id"], demo.run_dir(s)
    ev = [(0.0, panel([("Harness reset (not timed)", 34, "semibold", NAVY),
                       ("Quit and relaunch Keynote, rebuild the test document with AppleScript, select the shape.",
                        26, "regular", INK)], "Agent not started", col))]
    calls, tok, cost = demo.rcalls(s), 0, 0.0
    for c in calls:
        stem = rd / f"call{c['step']:02d}_{c['agent']}"
        t_send = stem.with_suffix(".prompt.txt").stat().st_mtime - t0
        t_recv = stem.with_suffix(".response.json").stat().st_mtime - t0
        who = "HostAgent (plans)" if c["agent"] == "host" else "AppAgent (acts)"
        head = (f"Call {c['step']} · {who}", 32, "semibold", NAVY)
        foot = f"Calls {c['step'] - 1} · {tok / 1000:.0f}K prompt tok · ${cost:.3f}"
        ev.append((t_send, panel([head, (f"Sending to GPT-6.1 Terra: screenshot + control list, "
                                         f"{c['prompt_tokens'] / 1000:.1f}K prompt tokens …", 26, "italic", GREY)],
                                 foot, col)))
        tok, cost = tok + c["prompt_tokens"], cost + c["cost"]
        resp = c.get("response") or {}
        thought = " ".join(str(resp.get("Thought") or resp.get("Observation") or "").split())
        lines = [head, (f"Reply after {c['latency_s']:.1f} s", 24, "italic", GREY),
                 (textwrap.shorten(thought, 330, placeholder=" …"), 25, "regular", INK)]
        if c["agent"] == "host" and resp.get("CurrentSubtask"):
            lines.append((f"Sub-task: {textwrap.shorten(str(resp['CurrentSubtask']), 200)}", 25, "semibold", NAVY))
        for q in demo.retrievals:
            if q["run_id"] == rid and q["step"] == c["step"]:
                lines.append((f"Retrieved {len(q['hits'])} controls from the map for this sub-task", 25, "semibold", col))
        acts = [a for a in demo.actions if a["run_id"] == rid and a["step"] == c["step"]]
        if acts:
            lines.append(("Actions", 27, "semibold", NAVY))
            lines += [(textwrap.shorten(fmt_action(a), 120), 24, "regular", INK) for a in acts]
        ev.append((t_recv, panel(lines, f"Calls {c['step']} · {tok / 1000:.0f}K prompt tok · ${cost:.3f}", col)))
    ok = r["success"]
    ev.append((r["ended"] - t0 - r.get("check_s", 0), panel(
        [("Agent finished", 34, "semibold", NAVY),
         (f"Checker (AppleScript): {'SUCCESS' if ok else 'FAILURE'}", 30, "semibold", GREEN if ok else RED)]
        + [(f"{'✓' if x.get('ok') else '✗'} {x['script']} = {x['observed']}", 24, "regular", INK) for x in r["check"]],
        f"Calls {r['llm_calls']} · {tok / 1000:.0f}K prompt tok · ${cost:.3f}", col)))
    return ev


def header(demo, s) -> Image.Image:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 100], fill=NAVY)
    x = chip(d, (24, 22), LABEL[s], COLORS[s], 30)
    d.text((x + 24, 14), textwrap.shorten(demo.task["prompt"], 100, placeholder=" …"), font=font(26, "italic"),
           fill="white")
    m = demo.env["models"]["terra"]
    d.text((x + 24, 54), f"Model: GPT-6.1 Terra ({m['model']}, effort {m['effort']}) · Keynote "
           f"{demo.env['apps']['Keynote']} · macOS {demo.env['macos']}", font=font(24), fill=MAIZE)
    return img


def build_clip(demo, s, build: Path) -> Path:
    vid, t0 = demo.out / "video" / f"{s}.mp4", float((demo.out / "video" / f"{s}.start").read_text())
    pdir = build / "panels" / s
    pdir.mkdir(parents=True, exist_ok=True)
    ev = clip_events(demo, s, t0)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vid)],
                               capture_output=True, text=True).stdout)
    header(demo, s).save(pdir / "bg.png")
    inputs, chain = ["-loop", "1", "-i", str(pdir / "bg.png"), "-i", str(vid)], []
    chain.append(f"[1:v]scale={SCREEN_W}:-2[scr];[0:v][scr]overlay=0:{SCREEN_Y}:shortest=1[v0]")
    for i, (t, im) in enumerate(ev):
        p = pdir / f"{i:03d}.png"
        im.save(p)
        inputs += ["-loop", "1", "-i", str(p)]
        end = ev[i + 1][0] if i + 1 < len(ev) else dur + 1
        chain.append(f"[v{i}][{i + 2}:v]overlay={PANEL_X}:{SCREEN_Y}:enable='between(t,{max(t, 0):.2f},{end:.2f})'"
                     f":shortest=1[v{i + 1}]")
    n, cut = len(ev), max(ev[1][0] - 1.0, 0.1)  # agent starts at the first call
    sp_setup, sp = SPEED["setup"], SPEED[s]
    badge = build / "panels" / f"badge_{s}.png"
    bimg = Image.new("RGB", (260, 56), MAIZE)
    ImageDraw.Draw(bimg).text((20, 10), f"{sp:g}× speed", font=font(30, "semibold"), fill=NAVY)
    bimg.save(badge)
    inputs += ["-loop", "1", "-i", str(badge)]
    chain.append(f"[v{n}][{n + 2}:v]overlay={W - 290}:22:shortest=1,split[a][b]")
    chain.append(f"[a]trim=0:{cut:.2f},setpts=(PTS-STARTPTS)/{sp_setup}[sa];"
                 f"[b]trim={cut:.2f},setpts=(PTS-STARTPTS)/{sp}[sb];[sa][sb]concat=n=2:v=1,fps={FPS},format=yuv420p[out]")
    out = build / "parts" / f"clip_{s}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chain), "-map", "[out]",
                    "-t", f"{cut / sp_setup + (dur - cut) / sp:.2f}", "-c:v", "h264_videotoolbox", "-b:v", "10M",
                    str(out)], check=True)
    return out


def still(png: Path, seconds: float, out: Path) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(png), "-t", f"{seconds}", "-vf",
                    f"fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.4,fade=t=out:st={seconds - 0.4}:d=0.4",
                    "-c:v", "h264_videotoolbox", "-b:v", "6M", str(out)], check=True)
    return out


def main(sweep: str) -> Path:
    demo = Demo(sweep)
    build = demo.out / "video" / "build"
    for sub in ("slides", "parts"):
        (build / sub).mkdir(parents=True, exist_ok=True)
    sl = build / "slides"
    seq: list[tuple[Path, float] | Path] = []
    slide_title(demo, sl / "00_title.png"); seq.append((sl / "00_title.png", 7))
    slide_task(demo, sl / "01_task.png"); seq.append((sl / "01_task.png", 14))
    slide_setup(demo, sl / "02_setup.png"); seq.append((sl / "02_setup.png", 16))
    for s in (s for s in LABEL if s in demo.runs):
        slide_config(demo, s, sl / f"10_{s}_config.png"); seq.append((sl / f"10_{s}_config.png", 16))
        seq.append(build_clip(demo, s, build))
        slide_result(demo, s, sl / f"11_{s}_result.png"); seq.append((sl / f"11_{s}_result.png", 12))
    slide_compare(demo, sl / "20_compare.png", build); seq.append((sl / "20_compare.png", 16))
    for i, (title, kicker, fig, body) in enumerate(RESULTS):
        p = sl / f"3{i}_results.png"
        slide_results(i, title, kicker, fig, body, p)
        seq.append((p, 16 if fig else 14))
    slide_end(sl / "99_end.png"); seq.append((sl / "99_end.png", 7))
    parts = [still(x[0], x[1], build / "parts" / f"{x[0].stem}.mp4") if isinstance(x, tuple) else x for x in seq]
    lst = build / "parts.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = demo.out / "video" / "macdmi_demo.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v",
                    "h264_videotoolbox", "-b:v", "8M", "-r", str(FPS), "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


if __name__ == "__main__":
    print(main(sys.argv[1] if len(sys.argv) > 1 else "demo/keynote_fade"))
