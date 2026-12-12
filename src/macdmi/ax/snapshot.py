"""AX tree -> list of controls with the paper's identifier (§4.1), tagged with their surface.

Control identifier (upstream ``get_control_identifier``): ``primary|control_type|ancestors`` where
primary is ``(AXIdentifier)`` when present, else the name, else ``[NoText]``; ancestors are the
3 nearest ancestors, each ``(AXIdentifier)``, name or ``[Unnamed]``, joined by ``/``.

Snapshots always start at the application element, so a control gets the same identifier whether
the crawler or the executor sees it. Each control records its *surface* (menubar, menu, popover,
sheet, window); the topmost operable surface (paper §4.3) is a filter over those tags.
"""
from __future__ import annotations

import re

from dataclasses import dataclass, field

ANCESTOR_COUNT = 3
MAX_DEPTH = 40
MAX_NODES = 8000

# Roles that can be interacted with; these become controls (UNG nodes / labelled controls).
CONTROL_ROLES = {
    "AXButton", "AXMenuItem", "AXMenuBarItem", "AXRadioButton", "AXCheckBox", "AXPopUpButton",
    "AXMenuButton", "AXDisclosureTriangle", "AXTextField", "AXTextArea", "AXComboBox", "AXSlider",
    "AXIncrementor", "AXColorWell", "AXLink", "AXTab", "AXDateField",
}
EDIT_ROLES = {"AXTextField", "AXTextArea", "AXComboBox", "AXDateField"}
CHROME_SUBROLES = {"AXCloseButton", "AXMinimizeButton", "AXZoomButton", "AXFullScreenButton",
                   "AXIncrementArrow", "AXDecrementArrow", "AXIncrementPage", "AXDecrementPage"}
# Document-content containers whose names are derived from the document text (Pages' AXPage
# description is "page 1, summary: <first words>"); as ancestors they contribute their role only,
# so identifiers do not change with the document's content (OS_DIFFERENCES §2).
CONTENT_ROLES = {"AXPage", "AXLayoutItem", "AXCell", "AXRow", "AXStaticText", "AXImage"}
SURFACE_ROLES = {"AXWindow": "window", "AXSheet": "sheet", "AXPopover": "popover", "AXMenu": "menu",
                 "AXMenuBar": "menubar"}
FRONT_ORDER = ("menu", "popover", "sheet", "window")  # topmost first


@dataclass
class Control:
    uid: str
    name: str
    role: str
    subrole: str
    identifier: str
    description: str
    value: object
    enabled: bool
    actions: list
    frame: tuple | None
    parent_uid: str | None
    path_names: list           # names of control ancestors, nearest last
    surface: str               # menubar | menu | popover | sheet | window
    surface_id: int            # hash of the surface element (tells windows apart)
    focused_window: bool       # inside the app's focused window
    ax_errors: dict = field(default_factory=dict)
    el: object = field(default=None, repr=False, compare=False)
    visible: bool = True       # its centre lies inside every enclosing scroll area / surface and the screen

    @property
    def control_type(self) -> str:
        return self.role[2:] if self.role.startswith("AX") else self.role

    def node(self) -> dict:
        """UNG node record (what the forest and serializer read)."""
        return {"name": self.name, "control_type": self.control_type, "description": self.description,
                "role": self.role, "subrole": self.subrole, "identifier": self.identifier,
                **({"ax_errors": self.ax_errors} if self.ax_errors else {})}


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def describe(el, errors: dict) -> dict:
    role = _s(el.attr("AXRole", errors))
    title, desc, help_ = _s(el.attr("AXTitle", errors)), _s(el.attr("AXDescription", errors)), _s(el.attr("AXHelp", errors))
    value = el.attr("AXValue", errors)
    plain = value if isinstance(value, (str, int, float, bool)) or value is None else str(value)
    name = title or desc or (_s(plain)[:60] if role in ("AXStaticText", "AXCell") else "")
    return {"role": role, "subrole": _s(el.attr("AXSubrole", errors)), "identifier": _s(el.attr("AXIdentifier", errors)),
            "name": name, "description": help_ or (desc if desc != name else ""), "value": plain}


def stable_id(info: dict) -> str:
    """AXIdentifier when it identifies the control. Menu items often carry their action selector
    (e.g. "fieldTypeSelectedWithMenuItem:"), shared by many items, so a selector-style
    identifier (ending in ':') is not used (OS_DIFFERENCES §2)."""
    ident = info["identifier"]
    return "" if ident.endswith(":") else ident


def token(info: dict) -> str:
    if stable_id(info):
        return f"({stable_id(info)})"
    if info["role"] in CONTENT_ROLES:
        return f"[{info['role']}]"
    return info["name"] or "[Unnamed]"


def identifier(info: dict, ancestors: list[str]) -> str:
    primary = f"({stable_id(info)})" if stable_id(info) else (info["name"] or "[NoText]")
    ctype = info["role"][2:] if info["role"].startswith("AX") else info["role"]
    return f"{primary}|{ctype}|{'/'.join(ancestors[:ANCESTOR_COUNT]) or '[NoAncestor]'}"


def is_control(info: dict) -> bool:
    if info["role"] == "AXMenuItem" and not info["name"]:
        return False  # menu separator
    return info["role"] in CONTROL_ROLES and info["subrole"] not in CHROME_SUBROLES


# Labelled for the agent only (observe=True), as in UFO2's CONTROL_LIST: ListItem/TreeItem (AXRow),
# DataItem (AXCell), ScrollBar, Image. The crawler and executor keep the navigation-only roles above.
CLIP_ROLES = {"AXScrollArea", "AXWindow", "AXMenu", "AXPopover", "AXSheet"}
_HEADER = re.compile(r"(,\s*)?(Column|Row) header cell")


def col_letter(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _row_texts(el, depth: int = 0) -> list[str]:
    out = []
    for c in el.children({}):
        r = c.attr("AXRole", {})
        t = _s(c.attr("AXValue", {})) if r in ("AXStaticText", "AXTextField") else _s(c.attr("AXTitle", {}))
        if t:
            out.append(t)
        elif depth < 3:
            out += _row_texts(c, depth + 1)
    return out


def _row_text(el) -> str:
    """The text a list row shows: its longest text, so a sample glyph ("Aa") next to a font name or an
    icon label does not name the row."""
    return max(_row_texts(el), key=len, default="")


def _screen() -> tuple[float, float, float, float]:
    import Quartz
    rects = [Quartz.CGDisplayBounds(d) for d in Quartz.CGGetActiveDisplayList(16, None, None)[1]]
    x0, y0 = min(r.origin.x for r in rects), min(r.origin.y for r in rects)
    x1 = max(r.origin.x + r.size.width for r in rects)
    y1 = max(r.origin.y + r.size.height for r in rects)
    return x0, y0, x1 - x0, y1 - y0


def _clip(a, b):
    if b is None:
        return a
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    return x0, y0, max(0.0, min(a[0] + a[2], b[0] + b[2]) - x0), max(0.0, min(a[1] + a[3], b[1] + b[3]) - y0)


def _inside(frame, clip) -> bool:
    if frame is None:
        return False
    cx, cy = frame[0] + frame[2] / 2, frame[1] + frame[3] / 2
    return clip[0] <= cx <= clip[0] + clip[2] and clip[1] <= cy <= clip[1] + clip[3]


def snapshot(app_el, closed_menus: bool = False, observe: bool = False) -> list[Control]:
    """All controls of the app in document order. With closed_menus=False only open menus are
    descended (what is on screen); the crawler passes True to read the whole menu tree. observe=True
    (the agent's view) also yields list rows, spreadsheet cells (named by address, content as value),
    scroll bars and named images, and sets `visible` from the enclosing scroll areas and the screen."""
    out: list[Control] = []
    focused = app_el.attr("AXFocusedWindow")
    errs0: dict = {}
    screen = _screen() if observe else (0.0, 0.0, 1e9, 1e9)

    def add(uid, name, role, info, value, el, parent_uid, names, surface, sid, in_focus, errors, clip):
        enabled = el.attr("AXEnabled", errors)
        frame = el.frame()
        out.append(Control(uid, name, role, info["subrole"], info["identifier"], info["description"], value,
                           True if enabled is None else bool(enabled), el.actions(errors), frame, parent_uid,
                           list(names), surface, sid, in_focus, errors, el, _inside(frame, clip)))

    def walk(el, ancestors, parent_uid, names, depth, surface, sid, in_focus, clip=None):
        clip = clip or screen
        if len(out) >= MAX_NODES or depth > MAX_DEPTH:
            return
        errors: dict = {}
        info = describe(el, errors)
        role = info["role"]
        if role == "AXMenuBarItem" and info["name"] == "Apple":
            return  # the system menu is never explored
        if role in SURFACE_ROLES:
            surface, sid = SURFACE_ROLES[role], hash(el)
            if role == "AXWindow":  # live apps return a raw AXUIElementRef here
                in_focus = focused is not None and el == (focused if hasattr(focused, "attr") else type(el)(focused))
        if observe and role in CLIP_ROLES:  # a surface may hang outside its parent window: it restarts from the screen
            clip = _clip(screen if role in SURFACE_ROLES else clip, el.frame())
        if observe and role == "AXRow":
            cells = [c for c in el.children(errors) if c.attr("AXRole", {}) == "AXCell"]
            here = [token(info)] + ancestors
            if cells and any(c.attr("AXTitle", {}) is not None for c in cells):  # spreadsheet row: one per cell
                for i, cell in enumerate(cells):
                    name = f"{col_letter(i)}{info['name']}"
                    content = _HEADER.sub("", _s(cell.attr("AXTitle", {}))).strip(", ")
                    add(f"{name}|Cell|{'/'.join(here[:ANCESTOR_COUNT])}", name, "AXCell", {**info, "subrole": ""},
                        content, cell, parent_uid, names, surface, sid, in_focus, {}, clip)
            else:  # list / outline row: one item named by the text it shows
                name = _row_text(el) or info["name"]
                add(identifier({**info, "name": name}, ancestors), name, "AXRow", info, None, el, parent_uid, names,
                    surface, sid, in_focus, errors, clip)
            return
        uid = parent_uid
        extra = observe and (role == "AXScrollBar" or (role == "AXImage" and info["name"]))
        if is_control(info) or extra:
            name = info["name"]
            if role == "AXScrollBar":
                name = "vertical scroll bar" if "Vertical" in _s(el.attr("AXOrientation", errors)) else "horizontal scroll bar"
            uid = identifier({**info, "name": name}, ancestors)
            add(uid, name, role, info, info["value"], el, parent_uid, names, surface, sid, in_focus, errors, clip)
            names = names + [name]
            if role == "AXScrollBar":
                return  # its arrows and thumb are chrome
        if role in ("AXMenuBarItem", "AXMenuItem") and not closed_menus and not el.attr("AXSelected", errors):
            return  # a closed submenu is not on screen
        if role in ("AXCell", "AXRow", "AXTextArea"):
            return  # data, not navigation structure
        for c in el.children(errors):
            walk(c, [token(info)] + ancestors, uid, names, depth + 1, surface, sid, in_focus, clip)

    for c in app_el.children(errs0):
        walk(c, [token(describe(app_el, errs0))], None, [], 0, "app", 0, False)
    return out


def topmost(controls: list[Control]) -> list[Control]:
    """Controls of the topmost operable surface (paper §4.3), plus the always-reachable menu bar.
    Order: open menu > popover > sheet > focused window > other windows."""
    menubar = [c for c in controls if c.surface == "menubar"]
    for kind in FRONT_ORDER[:-1]:
        layer = [c for c in controls if c.surface == kind]
        if layer:
            return layer + menubar
    focus = [c for c in controls if c.surface == "window" and c.focused_window]
    return (focus or [c for c in controls if c.surface == "window"]) + menubar
