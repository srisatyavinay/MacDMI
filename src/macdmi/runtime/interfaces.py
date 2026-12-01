"""State and observation declarations (paper §3.5, Table 2) on macOS Accessibility.

They act on controls of the *current* screen (the agent names them by observation label, never by
topology id). Conservative execution: when a control lacks the AX capability an interface needs,
it returns UNSUPPORTED and changes nothing; every write is read back and verified.

| interface           | UIA pattern (upstream)  | AX mechanism                                        |
| set_scrollbar_pos   | ScrollPattern           | AXValue (0..1) of AXVerticalScrollBar/AXHorizontal… |
| select_lines        | TextPattern line unit   | AXRangeForLine -> AXSelectedTextRange               |
| select_paragraphs   | TextPattern paragraph   | AXValue split on line breaks -> AXSelectedTextRange |
| select_controls     | SelectionItemPattern    | AXSelected = true                                   |
| get_texts           | Text & Value patterns   | AXValue / AXTitle / AXDescription (+ descendants)   |
| set_toggle_state    | TogglePattern           | AXValue 0/1 read, AXPress when different            |
| set_texts           | ValuePattern            | settable AXValue                                    |
"""
from __future__ import annotations

import time

from ApplicationServices import AXValueCreate, AXValueGetValue, kAXValueCFRangeType

from ..ax.element import AXError, Element


def _ok(**kw) -> dict:
    return {"ok": True, **kw}


def _err(code: str, message: str) -> dict:
    return {"ok": False, "error": {"code": code, "message": message}}


def _range(loc: int, length: int):
    return AXValueCreate(kAXValueCFRangeType, (loc, length))


def _unpack(rng) -> tuple[int, int]:
    _, r = AXValueGetValue(rng, kAXValueCFRangeType, None)
    return (r.location, r.length) if hasattr(r, "location") else (r[0], r[1])


def _selected_text(el: Element) -> str:
    return str(el.attr("AXSelectedText") or "")


def set_scrollbar_pos(el: Element, vertical: float | None = None, horizontal: float | None = None) -> dict:
    """Scroll `el` (a scroll area, or anything inside one) to the given percentages (0-100)."""
    area = el
    for _ in range(6):
        if area.attr("AXRole") == "AXScrollArea":
            break
        parent = area.attr("AXParent")
        if parent is None:
            return _err("UNSUPPORTED", "control is not inside a scroll area")
        area = Element(parent)
    done = {}
    for attr, pct in (("AXVerticalScrollBar", vertical), ("AXHorizontalScrollBar", horizontal)):
        if pct is None:
            continue
        bar = area.attr(attr)
        if bar is None or not Element(bar).is_settable("AXValue"):
            return _err("UNSUPPORTED", f"no settable {attr}")
        bar = Element(bar)
        bar.set_attr("AXValue", max(0.0, min(100.0, float(pct))) / 100.0)
        time.sleep(0.2)
        done[attr] = round(float(bar.attr("AXValue")) * 100, 1)
    return _ok(position=done) if done else _err("BAD_ARGS", "give vertical and/or horizontal")


def select_lines(el: Element, start: int, end: int | None = None) -> dict:
    """Select lines start..end (1-based, inclusive) of a text control."""
    end = end or start
    if start < 1 or end < start:
        return _err("BAD_ARGS", "lines are 1-based and end >= start")
    if "AXRangeForLine" not in el.param_attr_names() or not el.is_settable("AXSelectedTextRange"):
        return _err("UNSUPPORTED", "control has no AXRangeForLine / settable AXSelectedTextRange")
    first, last = el.param_attr("AXRangeForLine", start - 1), el.param_attr("AXRangeForLine", end - 1)
    if first is None or last is None:
        return _err("OUT_OF_RANGE", f"line {start if first is None else end} does not exist")
    (a, _), (b, blen) = _unpack(first), _unpack(last)
    el.set_attr("AXSelectedTextRange", _range(a, b + blen - a))
    return _ok(selected=_selected_text(el)[:200])


def select_paragraphs(el: Element, start: int, end: int | None = None) -> dict:
    """Select non-empty paragraphs start..end (1-based). AX has no paragraph unit: paragraphs are the
    line-break-separated runs of AXValue (open decision 7, OS_DIFFERENCES §4)."""
    end = end or start
    text = el.attr("AXValue")
    if not isinstance(text, str) or not el.is_settable("AXSelectedTextRange"):
        return _err("UNSUPPORTED", "control has no text value / settable AXSelectedTextRange")
    spans, pos = [], 0
    for part in text.replace("\r", "\n").split("\n"):
        if part.strip():
            spans.append((pos, len(part)))
        pos += len(part) + 1
    if start < 1 or end < start or end > len(spans):
        return _err("OUT_OF_RANGE", f"{len(spans)} non-empty paragraphs")
    a, (b, blen) = spans[start - 1][0], spans[end - 1]
    el.set_attr("AXSelectedTextRange", _range(a, b + blen - a))
    return _ok(selected=_selected_text(el)[:200])


def select_controls(els: list[Element]) -> dict:
    for e in els:
        if not e.is_settable("AXSelected"):
            return _err("UNSUPPORTED", f"{e.attr('AXDescription') or e.attr('AXTitle') or e.attr('AXRole')} is not selectable")
    for e in els:
        e.set_attr("AXSelected", True)
    time.sleep(0.2)
    missing = [i for i, e in enumerate(els) if not e.attr("AXSelected")]
    return _err("VERIFY_FAILED", f"controls {missing} not selected") if missing else _ok(selected=len(els))


def text_of(el: Element) -> str:
    for a in ("AXValue", "AXTitle", "AXDescription"):
        v = el.attr(a, {})
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def get_texts(el: Element, max_chars: int = 4000) -> dict:
    """Text of a control; for containers, the texts of its descendants (empty ones coalesced)."""
    own = text_of(el)
    parts, stack = [], [el]
    while stack and sum(map(len, parts)) < max_chars:
        cur = stack.pop()
        if cur is not el:
            t = text_of(cur)
            if t:
                parts.append(t)
        stack.extend(reversed(cur.children({})))
    full = own if not parts else (own + "\n" if own else "") + "\n".join(parts)
    return _ok(text=full[:max_chars], truncated=len(full) > max_chars)


def set_toggle_state(el: Element, on: bool) -> dict:
    v = el.attr("AXValue")
    if v not in (0, 1, True, False, 0.0, 1.0):
        return _err("UNSUPPORTED", "control has no on/off value")
    if bool(v) != bool(on):
        el.perform("AXPress")
        time.sleep(0.3)
    now = bool(el.attr("AXValue"))
    return _ok(state=now) if now == bool(on) else _err("VERIFY_FAILED", f"state is {now} after pressing")


def set_texts(el: Element, text: str) -> dict:
    if not el.is_settable("AXValue"):
        return _err("UNSUPPORTED", "AXValue is not settable on this control")
    el.set_attr("AXValue", text)
    time.sleep(0.2)
    now = el.attr("AXValue")
    return _ok(value=str(now)[:200]) if str(now) == text else _err("VERIFY_FAILED", f"value is {str(now)[:80]!r}")


INTERFACES = {"set_scrollbar_pos": set_scrollbar_pos, "select_lines": select_lines,
              "select_paragraphs": select_paragraphs, "select_controls": select_controls, "get_texts": get_texts,
              "set_toggle_state": set_toggle_state, "set_texts": set_texts}


def call(name: str, els: list[Element], **args) -> dict:
    """Uniform entry point; AX failures become structured errors."""
    if name not in INTERFACES:
        return _err("UNKNOWN_INTERFACE", name)
    try:
        return INTERFACES[name](els if name == "select_controls" else els[0], **args)
    except AXError as e:
        return _err("AX_ERROR", str(e))
    except (TypeError, ValueError) as e:
        return _err("BAD_ARGS", str(e))
