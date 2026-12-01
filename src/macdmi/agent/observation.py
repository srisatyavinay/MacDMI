"""What the agent sees each step: labelled controls of the topmost surface and an annotated screenshot.

As in UFO2, the image is the clean window (left) next to the same window with every control boxed
and labelled (right). Labels are alphabetic (A, B, ..., Z, AA, AB, ...) so they never look like
topology ids (paper §5.1). Labels are recomputed every step.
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
        return "\n".join(f'{{label: "{c["label"]}", control_text: "{c["control_text"]}", control_type: "{c["control_type"]}"}}'
                         for c in self.control_info)


def visible_controls(app) -> list[Control]:
    """Controls of the topmost surface that are on screen (have a frame), menu bar items included."""
    return [c for c in topmost(snapshot(app.element())) if c.frame is not None and c.frame[2] > 0 and c.frame[3] > 0]


def observe(app, out_dir: Path | None = None, step: int = 0, screenshot: bool = True, passive: bool = False) -> Observation:
    cs = visible_controls(app)
    controls = {label_for(i): c for i, c in enumerate(cs)}
    info = [{"label": l, "control_text": c.name or c.description or "", "control_type": c.control_type}
            for l, c in controls.items()]
    obs = Observation(controls, info)
    if screenshot:
        w = app.focused_window() or (app.windows() or [None])[0]
        if w is not None and w.frame() is not None:
            obs.window_frame = w.frame()
            obs.image_png, obs.files = _annotated(app.pid, obs.window_frame, controls, out_dir, step)
    if passive:
        obs.passive_texts = passive_texts(app)
    return obs


def _annotated(pid: int, frame: tuple, controls: dict, out_dir: Path | None, step: int) -> tuple[bytes, dict]:
    tmp = (out_dir or Path("/tmp")) / f"step{step:02d}_raw.png"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    inp.screenshot(pid, frame, str(tmp))
    clean = Image.open(tmp).convert("RGB")
    scale = clean.width / frame[2]  # Retina: pixels per point
    ann = clean.copy()
    draw = ImageDraw.Draw(ann)
    font = ImageFont.load_default(size=max(12, int(11 * scale)))
    for label, c in controls.items():
        x, y, w, h = c.frame
        box = [(x - frame[0]) * scale, (y - frame[1]) * scale, (x - frame[0] + w) * scale, (y - frame[1] + h) * scale]
        if box[2] < 0 or box[3] < 0 or box[0] > clean.width or box[1] > clean.height:
            continue  # menu bar items are outside the window image
        draw.rectangle(box, outline=(255, 0, 0), width=max(1, int(scale)))
        tw = draw.textlength(label, font=font)
        draw.rectangle([box[0], box[1], box[0] + tw + 4, box[1] + font.size + 4], fill=(255, 255, 0))
        draw.text((box[0] + 2, box[1] + 1), label, fill=(0, 0, 0), font=font)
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


def passive_texts(app, max_chars: int = 1500, per_item: int = 200) -> str:
    """Passive get_texts (paper §3.5): truncated text of the document's data items (body text areas,
    table cells), empty ones coalesced, sent before every DMI call."""
    w = app.focused_window()
    if w is None:
        return ""
    parts, stack, total = [], [w], 0
    while stack and total < max_chars:
        el = stack.pop()
        role = el.attr("AXRole", {})
        if role in ("AXTextArea", "AXCell"):
            t = text_of(el)
            if t:
                name = el.attr("AXDescription", {}) or el.attr("AXTitle", {}) or role[2:]
                parts.append(f"[{name}] {t[:per_item]}{'…' if len(t) > per_item else ''}")
                total += len(parts[-1])
            continue
        stack.extend(reversed(el.children({})))
    return "\n".join(parts)[:max_chars]
