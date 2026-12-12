"""What the agent sees each step: labelled controls of the topmost surface and an annotated screenshot.

As in UFO2 (upstream ufo/config/config_dev.yaml): the image is the clean window (left) next to the same
window with every control boxed and labelled (right), tags coloured by control type (ANNOTATION_COLORS);
the control list gives each control's current value (datavalue) with empty table cells compressed; the
AppAgent also gets the previous step's screenshot with the controls it acted on boxed
(INCLUDE_LAST_SCREENSHOT). Labels are alphabetic (A, B, ..., Z, AA, AB, ...) so they never look like
topology ids (paper §5.1), and are recomputed every step. Only controls actually visible get a label.
"""
from __future__ import annotations

import base64
import io
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..ax import input as inp
from ..ax.snapshot import Control, snapshot, topmost
from ..runtime.interfaces import text_of

MAX_IMAGE_WIDTH = 2400  # combined image; keeps image tokens bounded
# UFO2's ANNOTATION_COLORS, keyed by our control types (AX role without "AX")
COLORS = {"Button": "#FFF68F", "MenuButton": "#FFF68F", "TextField": "#A5F0B5", "ComboBox": "#D8B6D4",
          "PopUpButton": "#D8B6D4", "RadioButton": "#A5E7F0", "Tab": "#A5E7F0", "TextArea": "#FFD18A",
          "Row": "#D9C3FE", "MenuItem": "#E7FEC3", "MenuBarItem": "#E7FEC3", "ScrollBar": "#FEC3F8",
          "Cell": "#D6D6D6", "Link": "#91FFEB"}
DEFAULT_COLOR = "#FFF68F"
TOGGLES = {"AXCheckBox", "AXRadioButton", "AXDisclosureTriangle"}
NO_VALUE = {"AXButton", "AXMenuItem", "AXMenuBarItem", "AXRow", "AXImage", "AXLink", "AXMenuButton"}


def datavalue(c: Control) -> str:
    """The control's current value as UFO2's datavalue: text, selected item, on/off, scroll position."""
    v = c.value
    if c.role in TOGGLES:
        return {1: "on", 0: "off", True: "on", False: "off"}.get(v, "")
    if c.role == "AXScrollBar":
        try:
            return f"{round(float(v) * 100)}%"
        except (TypeError, ValueError):
            return ""
    if c.role in NO_VALUE or v is None:
        return ""
    return " ".join(str(v).split())[:80]


def label_for(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


@dataclass
class Observation:
    controls: dict                       # label -> Control
    control_info: list                   # [{label, control_text, control_type}]
    image_png: bytes | None = None
    window_frame: tuple | None = None
    passive_texts: str = ""
    files: dict = field(default_factory=dict)

    def image_b64(self) -> str | None:
        return base64.b64encode(self.image_png).decode() if self.image_png else None

    def control_text(self) -> str:
        """One line per control; runs of empty table cells are compressed to (control_text, label) pairs,
        as upstream's compress_dataitem_controls."""
        lines, empty = [], []
        for c in self.control_info:
            if c["control_type"] == "Cell" and not c["datavalue"]:
                empty.append(f'("{c["control_text"]}", "{c["label"]}")')
                continue
            if empty:
                lines.append("empty cells (control_text, label): " + ", ".join(empty))
                empty = []
            dv = f', datavalue: "{c["datavalue"]}"' if c["datavalue"] else ""
            lines.append(f'{{label: "{c["label"]}", control_text: "{c["control_text"]}", '
                         f'control_type: "{c["control_type"]}"{dv}}}')
        if empty:
            lines.append("empty cells (control_text, label): " + ", ".join(empty))
        return "\n".join(lines)


def visible_controls(app) -> list[Control]:
    """Controls of the topmost surface that are actually visible (inside every enclosing scroll area,
    surface and the screen), menu bar items included. Items scrolled out of a list or below a long
    menu's visible part get no label: the agent scrolls or types to reach them."""
    return [c for c in topmost(snapshot(app.element(), observe=True))
            if c.visible and c.frame is not None and c.frame[2] > 0 and c.frame[3] > 0]


class AppQuit(RuntimeError):
    """The app is no longer running mid-run (it quit or crashed); the run is a harness error, not data."""


def observe(app, out_dir: Path | None = None, step: int = 0, screenshot: bool = True, passive: bool = False) -> Observation:
    if not app.is_running():
        raise AppQuit(f"{app.bundle_id} is no longer running: it quit or crashed during the run (not caused by an agent action)")
    cs = visible_controls(app)
    controls = {label_for(i): c for i, c in enumerate(cs)}
    info = [{"label": l, "control_text": c.name or c.description or "", "control_type": c.control_type,
             "datavalue": datavalue(c)} for l, c in controls.items()]
    obs = Observation(controls, info)
    if screenshot:
        w = app.focused_window() or (app.windows() or [None])[0]
        if w is not None and w.frame() is not None:
            obs.window_frame = capture_region(w.frame(), cs)
            obs.image_png, obs.files = _annotated(obs.window_frame, controls, out_dir, step)
    if passive:
        obs.passive_texts = passive_texts(app)
    return obs


def capture_region(window: tuple, controls: list[Control]) -> tuple:
    """The window plus any open menu, popover or sheet hanging past it, clipped to the screen; the
    screenshot covers this region so pixels and AX frames share one coordinate frame."""
    x0, y0, x1, y1 = window[0], window[1], window[0] + window[2], window[1] + window[3]
    for c in controls:
        if c.surface in ("menu", "popover", "sheet") and c.frame:
            x0, y0 = min(x0, c.frame[0]), min(y0, c.frame[1])
            x1, y1 = max(x1, c.frame[0] + c.frame[2]), max(y1, c.frame[1] + c.frame[3])
    return _clip_to_screen((x0, y0, x1 - x0, y1 - y0))


def _clip_to_screen(r: tuple) -> tuple:
    from ..ax.snapshot import _clip, _screen
    return _clip(_screen(), r)


def _annotated(frame: tuple, controls: dict, out_dir: Path | None, step: int) -> tuple[bytes, dict]:
    tmp = (out_dir or Path("/tmp")) / f"step{step:02d}_raw.png"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    inp.screenshot_region(frame, str(tmp))
    clean = Image.open(tmp).convert("RGB")
    scale = clean.width / frame[2]  # Retina: pixels per point
    ann = clean.copy()
    _draw_boxes(ann, frame, scale, controls)
    both = Image.new("RGB", (clean.width * 2 + 10, clean.height), (255, 255, 255))
    both.paste(clean, (0, 0))
    both.paste(ann, (clean.width + 10, 0))
    if both.width > MAX_IMAGE_WIDTH:
        both = both.resize((MAX_IMAGE_WIDTH, int(both.height * MAX_IMAGE_WIDTH / both.width)))
    buf = io.BytesIO()
    both.save(buf, format="PNG")
    files = {"raw": str(tmp)}
    if out_dir is not None:
        ann_path = out_dir / f"step{step:02d}_annotated.png"
        ann_path.write_bytes(buf.getvalue())
        files["annotated"] = str(ann_path)
    return buf.getvalue(), files


def _draw_boxes(img: Image.Image, frame: tuple, scale: float, controls: dict, width: int | None = None) -> None:
    """Red box per control plus its label on a tag coloured by control type (UFO2 style)."""
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=max(12, int(11 * scale)))
    for label, c in controls.items():
        x, y, w, h = c.frame
        box = [(x - frame[0]) * scale, (y - frame[1]) * scale, (x - frame[0] + w) * scale, (y - frame[1] + h) * scale]
        if box[2] < 0 or box[3] < 0 or box[0] > img.width or box[1] > img.height:
            continue  # menu bar items are outside the window image
        draw.rectangle(box, outline=(255, 0, 0), width=width or max(1, int(scale)))
        tw = draw.textlength(label, font=font)
        draw.rectangle([box[0], box[1], box[0] + tw + 4, box[1] + font.size + 4],
                       fill=COLORS.get(c.control_type, DEFAULT_COLOR))
        draw.text((box[0] + 2, box[1] + 1), label, fill=(0, 0, 0), font=font)


def previous_image(prev: Observation, labels: list[str], out: Path | None = None) -> bytes | None:
    """The previous step's clean screenshot with the controls acted on boxed (UFO2's
    INCLUDE_LAST_SCREENSHOT); the plain screenshot when no labelled control was used."""
    raw = prev.files.get("raw") if prev is not None else None
    if not raw or prev.window_frame is None:
        return None
    img = Image.open(raw).convert("RGB")
    _draw_boxes(img, prev.window_frame, img.width / prev.window_frame[2],
                {l: prev.controls[l] for l in labels if l in prev.controls}, width=max(3, int(img.width / prev.window_frame[2]) * 3))
    if img.width > MAX_IMAGE_WIDTH // 2:
        img = img.resize((MAX_IMAGE_WIDTH // 2, int(img.height * (MAX_IMAGE_WIDTH // 2) / img.width)))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    if out is not None:
        out.write_bytes(buf.getvalue())
    return buf.getvalue()


def passive_texts(app, max_chars: int = 1500, per_item: int = 200) -> str:
    """Passive get_texts (paper §3.5): truncated text of the document's data items (body text areas,
    table cells), empty and duplicate ones coalesced, paragraphs marked with ¶; sent before every DMI call."""
    w = app.focused_window()
    if w is None:
        return ""
    parts, stack, total, seen = [], [w], 0, set()
    while stack and total < max_chars:
        el = stack.pop()
        role = el.attr("AXRole", {})
        if role in ("AXTextArea", "AXCell"):
            t = " ¶ ".join(x.strip() for x in str(text_of(el) or "").replace("\r", "\n").split("\n") if x.strip())
            if t and t not in seen:  # Pages exposes the body through several identical text areas
                seen.add(t)
                name = el.attr("AXDescription", {}) or el.attr("AXTitle", {}) or role[2:]
                parts.append(f"[{name}] {t[:per_item]}{'…' if len(t) > per_item else ''}")
                total += len(parts[-1])
            continue
        stack.extend(reversed(el.children({})))
    return "\n".join(parts)[:max_chars]
