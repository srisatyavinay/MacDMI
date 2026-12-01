"""Build the CSE 585 poster (30 x 40 in) from the course template (template.pptx, from
github.com/mosharaf/cse585 Resources/poster.pptx). The template's header band, logo and footer bar are
kept; title, team and footer text are replaced and the content panels are added to its single slide.
Every number comes from ../generated/numbers.tex and every plot from ../generated/figures/ (both written
by `python -m macdmi.eval.analysis main1 --paper paper/generated` from the logged runs).

    python3 paper/poster/build_poster.py        # -> paper/poster/macdmi_poster.pptx
"""
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
GEN = HERE.parent / "generated"
EMU = 914400
NAVY, MAIZE, INK, MUTED, TINT, WHITE = "00274C", "FFCB05", "1F2937", "4B5563", "EEF2F7", "FFFFFF"
FONT = "Gill Sans"
BODY, SMALL, HEAD = 2800, 2200, 4400            # hundredths of a point


def numbers() -> dict:
    out = {}
    for name, val in re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", (GEN / "numbers.tex").read_text()):
        out[name] = val.replace("\\%", "%").replace("--", "–").replace("\\$", "$")
    return out


N = numbers()


class Slide:
    def __init__(self):
        self.parts, self.next_id, self.images = [], 100, []

    def _id(self):
        self.next_id += 1
        return self.next_id

    @staticmethod
    def _xfrm(x, y, w, h):
        return (f'<a:xfrm><a:off x="{int(x * EMU)}" y="{int(y * EMU)}"/>'
                f'<a:ext cx="{int(w * EMU)}" cy="{int(h * EMU)}"/></a:xfrm>')

    def shape(self, x, y, w, h, fill, geom="roundRect", adj=None, name="Panel"):
        av = f'<a:gd name="adj" fmla="val {adj}"/>' if adj is not None else ""
        self.parts.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self._id()}" name="{name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>{self._xfrm(x, y, w, h)}<a:prstGeom prst="{geom}"><a:avLst>{av}</a:avLst></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>')

    def text(self, x, y, w, h, paras, anchor="t", name="Text", fill=None, geom="rect", inset=0.0):
        """paras: list of (runs, opts); runs: list of (text, {b, color, sz, i}); opts: {bullet, align, after}."""
        body = []
        for runs, o in paras:
            ppr = f'<a:pPr algn="{o.get("align", "l")}"'
            if o.get("bullet"):
                ppr += ' marL="380000" indent="-380000"><a:spcAft><a:spcPts val="{}"/></a:spcAft>'.format(o.get("after", 900))
                ppr += f'<a:buClr><a:srgbClr val="{NAVY}"/></a:buClr><a:buFont typeface="Arial"/><a:buChar char="&#8226;"/></a:pPr>'
            else:
                ppr += '><a:spcAft><a:spcPts val="{}"/></a:spcAft><a:buNone/></a:pPr>'.format(o.get("after", 900))
            rs = "".join(
                f'<a:r><a:rPr lang="en-US" sz="{r.get("sz", BODY)}" b="{1 if r.get("b") else 0}" i="{1 if r.get("i") else 0}" dirty="0">'
                f'<a:solidFill><a:srgbClr val="{r.get("color", INK)}"/></a:solidFill>'
                f'<a:latin typeface="{FONT}"/><a:cs typeface="{FONT}"/></a:rPr><a:t>{escape(t)}</a:t></a:r>'
                for t, r in runs)
            body.append(f"<a:p>{ppr}{rs}</a:p>")
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
        ins = int(inset * EMU)
        self.parts.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self._id()}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>{self._xfrm(x, y, w, h)}<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>{fill_xml}<a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{ins}" tIns="{ins}" rIns="{ins}" bIns="{ins}" anchor="{anchor}"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{"".join(body)}</p:txBody></p:sp>')

    def arrow(self, x1, y1, x2, y2):
        x, y, w, h = min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)
        flip = (' flipH="1"' if x2 < x1 else "") + (' flipV="1"' if y2 < y1 else "")
        self.parts.append(
            f'<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="{self._id()}" name="Arrow"/><p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr>'
            f'<p:spPr><a:xfrm{flip}><a:off x="{int(x * EMU)}" y="{int(y * EMU)}"/><a:ext cx="{int(w * EMU)}" cy="{int(h * EMU)}"/></a:xfrm>'
            f'<a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>'
            f'<a:ln w="50800"><a:solidFill><a:srgbClr val="{NAVY}"/></a:solidFill><a:tailEnd type="triangle" w="med" len="med"/></a:ln>'
            f'</p:spPr></p:cxnSp>')

    def image(self, path: Path, x, y, w, descr):
        """Width-driven placement; height from the PNG's aspect ratio."""
        pw, ph = (int(v) for v in re.findall(r"pixel(?:Width|Height): (\d+)",
                                             subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
                                                            capture_output=True, text=True).stdout))
        h = w * ph / pw
        rid = f"rIdP{len(self.images) + 1}"
        self.images.append((rid, path))
        self.parts.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{self._id()}" name="{escape(path.stem)}" descr="{escape(descr)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr>{self._xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
        return h

    # ---- composite pieces ------------------------------------------------------------------------
    def panel(self, x, y, w, h, number, title):
        self.shape(x, y, w, h, WHITE, adj=3000, name=f"Panel {number}")
        self.shape(x + 0.45, y + 0.4, 0.85, 0.85, MAIZE, geom="ellipse", name=f"Badge {number}")
        self.text(x + 0.45, y + 0.4, 0.85, 0.85, [([(str(number), {"b": 1, "color": NAVY, "sz": 3200})], {"align": "ctr", "after": 0})],
                  anchor="ctr", name=f"Badge text {number}")
        self.text(x + 1.5, y + 0.3, w - 1.9, 1.05, [([(title, {"b": 1, "color": NAVY, "sz": HEAD})], {"after": 0})],
                  anchor="ctr", name=f"Heading {number}")
        return y + 1.55                                  # first content line

    def stat(self, x, y, w, value, label, value_sz=6000):
        self.text(x, y, w, 1.15, [([(value, {"b": 1, "color": NAVY, "sz": value_sz})], {"align": "ctr", "after": 0})],
                  anchor="b", name="Stat value")
        self.text(x, y + 1.2, w, 1.0, [([(label, {"color": MUTED, "sz": SMALL})], {"align": "ctr", "after": 0})],
                  name="Stat label")


def bullets(items, sz=BODY, after=900):
    out = []
    for it in items:
        runs = it if isinstance(it, list) else [(it, {})]
        out.append(([(t, {**{"sz": sz}, **r}) for t, r in runs], {"bullet": True, "after": after}))
    return out


def para(text, sz=BODY, after=900, **r):
    return ([(text, {"sz": sz, **r})], {"after": after})


def png(name: str, out_dir: Path) -> Path:
    dst = out_dir / f"{name}.png"
    subprocess.run(["sips", "-s", "format", "png", "--resampleWidth", "4200", str(GEN / "figures" / f"{name}.pdf"),
                    "--out", str(dst)], capture_output=True, check=True)
    return dst


def build(out: Path) -> None:
    s = Slide()
    tmp = Path(tempfile.mkdtemp())
    L, LW, R, RW, TOP = 0.9, 9.0, 10.4, 18.7, 5.0     # left column, right area, top of content

    # ---- left column ------------------------------------------------------------------------------
    y = s.panel(L, TOP, LW, 9.1, 1, "Abstract")
    s.text(L + 0.45, y, LW - 0.9, 7.3, [para(
        "Computer-use agents spend most of their LLM calls clicking through menus and panels. DMI (EuroSys '26) "
        "lets the model declare which control to reach while deterministic code navigates, but it exists only for "
        "Windows. We port DMI to the macOS Accessibility API, release it as an MCP server, build iWork-20, a 20-task suite for Pages, Numbers and "
        f"Keynote with verified AppleScript checkers, and run {N['Runs']} agent runs with two GPT-6 models. DMI cuts "
        f"core steps from {N['CoreTerraGui']} to {N['CoreTerraDmi']} (Terra) and from {N['CoreLunaGui']} to "
        f"{N['CoreLunaDmi']} (Luna) for {N['CostPremiumTerra']} more cost, thanks to prompt caching, and exposes two "
        "design gaps: topology paths that depend on transient UI states, and blind toggling of stateful menu items.",
        sz=2800, after=0)], name="Abstract text")

    y = s.panel(L, 14.5, LW, 6.1, 2, "Problem")
    s.text(L + 0.45, y, LW - 0.9, 4.5, bullets([
        "GUIs are imperative: changing a font means open a panel, find a list, scroll, click; one LLM call per screen.",
        "Long action chains cost tokens and time, and every step can fail.",
        "DMI's declarative interface has only been built and tested on Windows with Microsoft Office.",
        "macOS MCP servers still expose only imperative clicks, typing and key presses.",
    ], sz=2700, after=700), name="Problem text")

    y = s.panel(L, 21.0, LW, 7.3, 3, "Motivation")
    s.stat(L + 0.3, y - 0.1, 4.1, "44→74%", "task success, 27 Office tasks [1]")
    s.stat(L + 4.6, y - 0.1, 4.1, "−43.5%", "steps; the forest alone did not help [1]")
    s.text(L + 0.45, y + 2.35, LW - 0.9, 3.3, bullets([
        [("RQ1 ", {"b": 1, "color": NAVY}), ("Can DMI's UI map be built and kept stable on macOS, and at what cost?", {})],
        [("RQ2 ", {"b": 1, "color": NAVY}), ("Does declaring instead of clicking make agents more efficient on iWork?", {})],
        [("RQ3 ", {"b": 1, "color": NAVY}), ("Where and why does it fail?", {})],
    ], sz=2600, after=600), name="Research questions")

    y = s.panel(L, 28.7, LW, 9.2, 4, "iWork-20 benchmark")
    s.stat(L + 0.2, y - 0.1, 2.85, "20", "tasks")
    s.stat(L + 3.07, y - 0.1, 2.85, "3", "apps: Pages, Numbers, Keynote", value_sz=6000)
    s.stat(L + 5.95, y - 0.1, 2.85, "8", "OSWorld-W tasks, word for word")
    s.text(L + 0.45, y + 2.3, LW - 0.9, 5.4, bullets([
        "Each task builds its start document with AppleScript; no downloads, same state every run.",
        "AppleScript checkers read the real document state (fonts, number formats, header freezing, slide size), never the agent's claim.",
        "Every checker fails on the untouched document and passes after a scripted solution.",
        "Before each run: quit the app, clear recently used fonts, rebuild the document, apply setup steps.",
    ], sz=2500, after=500), name="Benchmark text")

    # ---- right area -------------------------------------------------------------------------------
    y = s.panel(R, TOP, RW, 9.4, 5, "Solution: MacDMI")
    bw, bh, gap = 3.95, 1.55, 0.55
    rows = [("Offline, once per app", ["Fixture document + context setup", "DFS differential crawl over AX",
                                       "UI navigation graph", f"Forest + core ({N['CoreTokPages']}–{N['CoreTokNumbers']} tokens)"]),
            ("Online, every step", ["LLM agent declares visit([id])", "Executor: find, close, walk the path",
                                    "AX actions: AXPress, AXValue", "Pages · Numbers · Keynote"])]
    for r, (label, boxes) in enumerate(rows):
        yy = y + 0.55 + r * 2.35
        s.text(R + 0.45, yy - 0.55, 8, 0.5, [para(label, sz=2000, after=0, b=1, color=MUTED)], name="Row label")
        for i, t in enumerate(boxes):
            xx = R + 0.45 + i * (bw + gap)
            s.text(xx, yy, bw, bh, [para(t, sz=2500, after=0, b=1, color=NAVY)], anchor="ctr", name="Flow box",
                   fill=TINT, geom="roundRect", inset=0.15)
            if i < len(boxes) - 1:
                s.arrow(xx + bw + 0.06, yy + bh / 2, xx + bw + gap - 0.06, yy + bh / 2)
    s.text(R + 0.45, y + 5.15, RW / 2 - 0.6, 3.6, bullets([
        f"Crawl: {N['RangeCrawlMin']} min per app, {N['RangeConfig']} config items per app plus {N['SharedRules']} shared rules.",
        "Restore after each probe: Escape, close, re-press, re-select, Cmd+Z ×4, then relaunch.",
    ], sz=2500, after=500), name="Solution text left")
    s.text(R + RW / 2 + 0.15, y + 5.15, RW / 2 - 0.6, 3.6, bullets([
        "Declarations on AX (AXSelectedTextRange, AXValue, AXPress), each write read back.",
        "Released as an open-source MCP server: 11 tools (visit, further_query, state and observation).",
        "macOS fixes: stale menu state, Screen View, recent fonts, localized names.",
    ], sz=2500, after=500), name="Solution text right")

    y = s.panel(R, 14.8, RW, 12.3, 6, f"Results · RQ2 efficiency ({N['Runs']} runs)")
    cw = (RW - 0.6) / 4
    s.stat(R + 0.3, y - 0.15, cw, f"{N['SRTerraDmi']}", f"success with DMI (Terra; {N['SRTerraGui']} GUI-only)", value_sz=5400)
    s.stat(R + 0.3 + cw, y - 0.15, cw, f"{N['CoreTerraGui']}→{N['CoreTerraDmi']}", "core steps, GPT-6.1 Terra", value_sz=5400)
    s.stat(R + 0.3 + 2 * cw, y - 0.15, cw, f"{N['CoreLunaGui']}→{N['CoreLunaDmi']}", "core steps, GPT-6 Luna", value_sz=5400)
    s.stat(R + 0.3 + 3 * cw, y - 0.15, cw, f"+{N['CostPremiumTerra']}", f"cost per run ({N['CacheTerraDmi']} of prompt cached)", value_sz=5400)
    fy = y + 2.35
    fh = s.image(png("fig_steps_cost", tmp), R + 0.6, fy, RW - 1.2, "Core steps and cost per successful run by interface and model")
    s.text(R + 0.45, fy + fh + 0.15, RW - 0.9, 1.6, [para(
        f"Every interface solves nearly every task, so DMI's gain is efficiency: fewer steps, most on deep inspector tasks "
        f"and for the smaller model. Agents still mixed GUI and visit ({N['GuiShareDmi']} of S3 actions were GUI clicks).",
        sz=2500, after=0)], name="RQ2 takeaway")

    y = s.panel(R, 27.5, 11.8, 10.4, 7, "RQ1 topology · RQ3 failures")
    fh = s.image(png("fig_stability", tmp), R + 0.35, y, 11.1, "Control ID stability and replay rate per app and condition")
    s.text(R + 0.45, y + fh + 0.15, 10.9, 4.0, bullets([
        [("IDs are stable, paths are not: ", {"b": 1, "color": NAVY}),
         (f"only {N['RangeReplayRelaunch']}% of core paths replay from a clean start; the crawler records paths through transient states.", {})],
        [("Both failures: ", {"b": 1, "color": NAVY}),
         ("visit switched 'Freeze Header Columns' off. The topology has no menu-item state; GUI-only agents saw the checkmark.", {})],
    ], sz=2500, after=500), name="RQ1 RQ3 text")
    sy = 27.5 + 10.4 - 2.6
    for i, (v, lab) in enumerate(((f"{N['VisitCmdsOk']}/{N['VisitCmds']}", "visit commands succeeded"),
                                  (N["VisitRunsTerra"], "Terra S3 runs that used visit"),
                                  (N["OneShotPctTerra"], "Terra DMI successes in one step (DMI paper: >61%)"))):
        s.stat(R + 0.3 + i * 3.75, sy, 3.6, v, lab, value_sz=4800)

    y = s.panel(R + 12.2, 27.5, RW - 12.2, 10.4, 8, "Next steps")
    s.text(R + 12.65, y, RW - 13.1, 6.0, bullets([
        "Validate topologies by replaying every path from a clean start.",
        "Expose toggle state; make visit idempotent (\"ensure on\").",
        "Selection primitives for slides and cells, for one-shot tasks.",
        "Harder, longer iWork tasks; more apps (Calculator support is ready).",
        "Name-independent matching for localized UIs.",
    ], sz=2600, after=700), name="Next steps text")
    s.text(R + 12.6, 27.5 + 10.4 - 2.55, RW - 13.0, 2.15, [para(
        "Declarative access carries over to macOS; validated maps and stateful declarations are what is missing.",
        sz=2400, after=0, b=1, color=NAVY)], anchor="ctr", name="Takeaway", fill=TINT, geom="roundRect", inset=0.2)

    s.text(L, 37.95, 28.2, 0.5, [para(
        "[1] Y. Wang, M. Li, H. Chen, \"From Imperative to Declarative: Towards LLM-friendly OS Interfaces for Boosted "
        "Computer-Use Agents,\" EuroSys '26. Baseline agent: UFO2. OSWorld-W tasks from Windows Agent Arena.",
        sz=1500, after=0, color=MUTED)], name="References")

    # ---- write ------------------------------------------------------------------------------------
    work = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(HERE / "template.pptx") as z:
        z.extractall(work)
    slide = work / "ppt/slides/slide1.xml"
    xml = slide.read_text()
    for old, new in (('sz="5778" dirty="0"/><a:t>Team<', 'sz="4800" dirty="0"/><a:t>Team<'),
                     (">Title<", ">MacDMI: Declarative GUI Interfaces for LLM Agents on macOS<"),
                     (">Team<", ">Sri Satya Vinay Venneti  |  Aiden Dsouza  |  Samir Khanna  |  Arshdeep Singh<"),
                     (">EECS 598 004 Systems for Generative AI<", ">CSE 585: Advanced Scalable Systems for Agentic AI · Fall 2026<")):
        assert old in xml, old
        xml = xml.replace(old, new)
    xml = xml.replace('sz="9778" dirty="0"/><a:t>MacDMI', 'sz="6800" dirty="0"/><a:t>MacDMI')  # fit one line
    for old_box in ('<a:off x="904033" y="627554"/><a:ext cx="25792538"', '<a:off x="-716984" y="2457295"/><a:ext cx="28865968"'):
        assert old_box in xml, old_box               # title and team: start right of the logo
        y_attr = old_box.split('y="')[1].split('"')[0]
        xml = xml.replace(old_box, f'<a:off x="{int(4.0 * EMU)}" y="{y_attr}"/><a:ext cx="{int(25.3 * EMU)}"')
    xml = xml.replace('sz="4400" dirty="0"><a:solidFill><a:srgbClr val="2F4C83"/></a:solidFill></a:rPr><a:t>CSE',
                      'sz="3600" dirty="0"><a:solidFill><a:srgbClr val="2F4C83"/></a:solidFill></a:rPr><a:t>CSE')
    xml = xml.replace("</p:spTree>", "".join(s.parts) + "</p:spTree>", 1)
    slide.write_text(xml)
    rels = work / "ppt/slides/_rels/slide1.xml.rels"
    r = rels.read_text()
    for rid, path in s.images:
        shutil.copy(path, work / "ppt/media" / f"poster_{path.name}")
        r = r.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                                          f'relationships/image" Target="../media/poster_{path.name}"/></Relationships>')
    rels.write_text(r)
    out.unlink(missing_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        ct = work / "[Content_Types].xml"
        z.write(ct, "[Content_Types].xml")
        for f in sorted(work.rglob("*")):
            if f.is_file() and f != ct:
                z.write(f, f.relative_to(work).as_posix())
    print(out)


if __name__ == "__main__":
    build(HERE / "macdmi_poster.pptx")
