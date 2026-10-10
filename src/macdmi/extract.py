"""AX tree -> compact control model with stable IDs (proposal section 4.1)."""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field

SEMANTIC = {
    "MenuBarItem", "MenuItem", "Button", "CheckBox", "RadioButton", "PopUpButton",
    "MenuButton", "TextField", "TextArea", "ComboBox", "Slider", "StaticText",
    "Window", "Sheet", "Tab", "DisclosureTriangle", "Stepper",
}
MENU_ROLES = {"MenuBarItem", "MenuItem"}
MAX_NODES = 4000
MAX_DEPTH = 14


@dataclass
class Control:
    id: str
    role: str
    label: str
    value: object = None
    enabled: bool = True
    mark: str = ""          # menu check mark ("✓", "•", "-") - the state of checkable menu items
    selected: bool = False  # open menu / selected tab
    actions: list = field(default_factory=list)
    parent_id: str | None = None
    path_hint: str = ""     # "Format > Font" for a menu item; window title for window content
    kind: str = "window"    # "menu" (reachable only via menus) or "window"
    in_tabs: bool = False   # inside a toolbar / tab group: radio buttons here switch panes

    def to_json(self) -> dict:
        return asdict(self)


@dataclass
class Snapshot:
    controls: dict          # id -> Control, in document order
    nodes: dict             # id -> live AX node (not serialised)

    def __contains__(self, cid):
        return cid in self.controls

    def children_of(self, cid):
        return [c for c in self.controls.values() if c.parent_id == cid]

    def depth(self, cid) -> int:
        d, c = 0, self.controls[cid]
        while c.parent_id and c.parent_id in self.controls:
            c = self.controls[c.parent_id]
            d += 1
        return d


def _label(node, role) -> str:
    if role == "StaticText":
        return str(node.title or node.value or node.identifier or "")
    if role == "MenuItem":  # separators have no title but an "_NS:n" identifier: not controls
        return str(node.title or "")
    return str(node.title or node.identifier or "")


def snapshot(app, bundle_id: str | None = None) -> Snapshot:
    """Walk the app's menu bar and windows into a flat, ordered control table."""
    bundle = bundle_id or getattr(app, "bundle_id", "")
    controls: dict[str, Control] = {}
    nodes: dict[str, object] = {}
    used: dict[str, int] = {}

    def make_id(chain, role, label, idx) -> str:
        key = f"{bundle}|{'/'.join(chain)}|{role}|{label}|{idx}"
        n = used.get(key, 0)
        used[key] = n + 1
        if n:
            key += f"#{n}"
        return hashlib.sha1(key.encode()).hexdigest()[:8]

    def walk(node, emit_parent, chain, hint, kind, depth, in_tabs=False):
        if len(controls) >= MAX_NODES or depth > MAX_DEPTH:
            return
        seen: dict[tuple, int] = {}
        for ch in node.children():
            role = ch.role
            if role == "Menu":  # transparent container between menu items and their parent
                walk(ch, emit_parent, chain, hint, kind, depth + 1, in_tabs)
                continue
            label = _label(ch, role)
            if role == "MenuItem" and not label:  # separator
                continue
            if role == "MenuBarItem" and label == "Apple":  # system menu: never explored
                continue
            emit = role in SEMANTIC
            if not emit:
                walk(ch, emit_parent, chain + ([f"{role}:{label}"] if label else []), hint, kind, depth + 1,
                     in_tabs or role in ("TabGroup", "Toolbar"))
                continue
            k = (role, label)
            idx = seen[k] = seen.get(k, -1) + 1
            cid = make_id(chain, role, label if role != "Window" else "", idx)
            title_val = ch.value if role not in ("Window",) else None
            ctrl = Control(
                id=cid, role=role, label=label if role != "Window" else str(ch.title or "Window"),
                value=title_val if role in ("StaticText", "TextField", "TextArea", "CheckBox",
                                            "RadioButton", "Slider", "PopUpButton", "ComboBox", "Stepper") else None,
                enabled=ch.enabled, mark=ch.mark if role == "MenuItem" else "",
                selected=ch.selected if role in MENU_ROLES or role in ("RadioButton", "Tab") else False,
                actions=ch.actions() if role not in ("StaticText", "TextArea") else [],
                parent_id=emit_parent, path_hint=hint, kind=kind, in_tabs=in_tabs,
            )
            controls[cid] = ctrl
            nodes[cid] = ch
            child_hint = f"{hint} > {label}" if (kind == "menu" and hint and role != "MenuBarItem") else (
                label if kind == "menu" and role == "MenuBarItem" else hint)
            walk(ch, cid, chain + ([f"{role}:{label}"] if role != "Window" else ["Window"]),
                 child_hint, kind, depth + 1, in_tabs)

    for i, root in enumerate(app.roots()):
        if root.role == "MenuBar":
            walk(root, None, ["MenuBar"], "", "menu", 0)
        else:
            walk_root = [root]

            class _Wrap:  # present the window itself as the single child of a pseudo-root
                def children(self, r=root):
                    return [r]
            walk(_Wrap(), None, [], "", "window", 0)
    return Snapshot(controls, nodes)


def label_of(c: Control) -> str:
    return c.label or c.role


def render(snap: Snapshot, visible_only: bool = False, controls=None) -> str:
    """Compact text for the LLM. With visible_only, closed menus stay collapsed
    (what an imperative agent actually sees before it clicks a menu open)."""
    lines = []
    ctrls = snap.controls
    skip_under: set[str] = set()
    for cid, c in ctrls.items():
        if controls is not None and cid not in controls:
            continue
        if visible_only:
            if c.parent_id in skip_under:
                skip_under.add(cid)
                continue
            if c.role in MENU_ROLES and not c.selected:
                skip_under.add(cid)  # its children stay hidden
        indent = "  " * snap.depth(cid)
        extra = ""
        if c.value not in (None, ""):
            extra += f" ={c.value!r}"
        if c.mark:
            extra += f" [{c.mark}]"
        if c.selected and c.role not in MENU_ROLES:
            extra += " (selected)"
        if not c.enabled:
            extra += " (disabled)"
        lines.append(f"{indent}[{cid}] {c.role} \"{c.label}\"{extra}")
    return "\n".join(lines)
