"""In-memory fake of an iWork-like app behind the Element / App interfaces (no permissions needed).

Menu bar: Format > {Font > {Bold, Italic}, Settings…} and File > {Save, Print…} (blocked).
Window "doc": toolbar PopUpButton "Zoom" (opens a menu 50% / 100%), inspector tabs Style / Layout
(Style shows CheckBox "Shadow", Layout shows CheckBox "Columns"), TextArea "Body".
Settings… opens a sheet with CheckBox "Autosave" and buttons OK / Cancel. Escape closes the
innermost overlay (open menu, popup menu, or sheet).
"""
from __future__ import annotations

import itertools

_ids = itertools.count(1)


class FakeElement:
    def __init__(self, role, title="", *, identifier="", subrole="", value=None, children=None, actions=None,
                 description="", frame=(10, 10, 20, 20), settable=()):
        self.uid = next(_ids)
        self.a = {"AXRole": role, "AXTitle": title, "AXIdentifier": identifier, "AXSubrole": subrole,
                  "AXValue": value, "AXDescription": description, "AXEnabled": True, "AXSelected": False}
        self._children = children if callable(children) else (lambda c=children or []: c)
        self._actions = actions or {}
        self._frame = frame
        self.settable = set(settable)

    def __eq__(self, o):
        return isinstance(o, FakeElement) and o.uid == self.uid

    def __hash__(self):
        return self.uid

    def attr(self, name, errors=None):
        return self.a.get(name)

    def actions(self, errors=None):
        return list(self._actions)

    def children(self, errors=None):
        return list(self._children())

    def frame(self):
        return self._frame

    def perform(self, action="AXPress"):
        self._actions[action]()

    def set_attr(self, name, value):
        if name not in self.settable:
            raise AssertionError(f"{name} not settable")
        self.a[name] = value

    def is_settable(self, name):
        return name in self.settable

    def param_attr_names(self):
        return []


class FakeApp:
    bundle_id = "com.example.fake"
    pid = 4242

    def is_running(self) -> bool:
        return True

    def __init__(self):
        self.reset_state()

    def reset_state(self):
        """Back to the fixture state, rebuilt in place (callbacks stay bound to this instance)."""
        self.tab = "Style"
        self.popup_open = False
        self.sheet_open = False
        self.open_menus: list[FakeElement] = []
        self.pressed: list[str] = []
        self.bold = 0
        self.columns = 0
        self.zoom = "100%"
        self._build()

    # ---- structure ---------------------------------------------------------------------------
    def _press(self, name, fn=None):
        def go():
            self.pressed.append(name)
            if fn:
                fn()
        return {"AXPress": go}

    def _menu_item(self, title, fn=None, sub=None, ident=""):
        item = FakeElement("AXMenuItem", title, identifier=ident)
        def press():
            self.pressed.append(title)
            if sub is not None:
                self.open_menus.append(item)
                item.a["AXSelected"] = True
            else:
                self._close_menus()
                if fn:
                    fn()
        item._actions = {"AXPress": press}
        if sub is not None:
            item._children = lambda: [FakeElement("AXMenu", children=sub)]
        return item

    def _close_menus(self):
        for m in self.open_menus:
            m.a["AXSelected"] = False
        self.open_menus.clear()

    def _build(self):
        def toggle_bold():
            self.bold ^= 1
        font = [self._menu_item("Bold", toggle_bold, ident="toggleBold:"), self._menu_item("Italic", ident="toggleItalic:")]
        fmt_items = [self._menu_item("Font", sub=font), self._menu_item("Settings…", self._open_sheet)]
        file_items = [self._menu_item("Save"), self._menu_item("Print…")]
        self.menubar_items = []
        for title, items in (("Format", fmt_items), ("File", file_items)):
            mb = FakeElement("AXMenuBarItem", title, children=[FakeElement("AXMenu", children=items)])
            def open_(mb=mb):
                self._close_menus()
                self.open_menus.append(mb)
                mb.a["AXSelected"] = True
            mb._actions = {"AXPress": open_}
            self.menubar_items.append(mb)
        self.menubar = FakeElement("AXMenuBar", children=self.menubar_items)

        def set_zoom(v):
            def f():
                self.zoom = v
                self.popup_open = False
            return f
        self.zoom_items = [FakeElement("AXMenuItem", v, actions=self._press(v, set_zoom(v))) for v in ("50%", "100%")]
        self.zoom_menu = FakeElement("AXMenu", children=self.zoom_items)
        zoom = FakeElement("AXPopUpButton", "Zoom", identifier="zoom", actions=self._press("Zoom", self._open_popup),
                           children=lambda: [self.zoom_menu] if self.popup_open else [])
        tabs = [FakeElement("AXRadioButton", t, identifier=f"tab{t}", actions=self._press(t, self._tab(t)))
                for t in ("Style", "Layout")]
        self.tabs = tabs
        self._sync_tabs()
        self.shadow = FakeElement("AXCheckBox", "Shadow", identifier="shadow", value=0, settable={"AXValue"},
                                  actions=self._press("Shadow", lambda: self.shadow.a.update(AXValue=1 - self.shadow.a["AXValue"])))
        self.col = FakeElement("AXCheckBox", "Columns", identifier="columns", value=0,
                               actions=self._press("Columns", self._toggle_columns))
        pane = FakeElement("AXGroup", "Inspector", identifier="inspector",
                           children=lambda: tabs + ([self.shadow] if self.tab == "Style" else [self.col]))
        self.body = FakeElement("AXTextArea", "Body", identifier="body", value="Title\nFirst para\n\nSecond para",
                                settable={"AXSelectedTextRange", "AXValue", "AXFocused"})
        self.autosave = FakeElement("AXCheckBox", "Autosave", identifier="autosave", value=0,
                                    actions=self._press("Autosave"))
        ok = FakeElement("AXButton", "OK", actions=self._press("OK", self._close_sheet))
        cancel = FakeElement("AXButton", "Cancel", actions=self._press("Cancel", self._close_sheet))
        self.sheet = FakeElement("AXSheet", "Settings", children=[self.autosave, ok, cancel])
        close_btn = FakeElement("AXButton", subrole="AXCloseButton", actions=self._press("close"))
        self.window = FakeElement("AXWindow", "doc", identifier="docwin",
                                  children=lambda: [close_btn, zoom, pane, self.body] + ([self.sheet] if self.sheet_open else []))
        self.window.a["AXMain"] = True
        self.app_el = FakeElement("AXApplication", "Fake", children=lambda: [self.window, self.menubar])
        self.app_el.a["AXFocusedWindow"] = self.window

    def _tab(self, t):
        def f():
            self.tab = t
            self._sync_tabs()
        return f

    def _sync_tabs(self):
        for t in self.tabs:
            t.a["AXValue"] = 1 if t.a["AXTitle"] == self.tab else 0

    def _toggle_columns(self):
        self.columns ^= 1
        self.col.a["AXValue"] = self.columns

    def _open_popup(self):
        self.popup_open = True

    def _open_sheet(self):
        self.sheet_open = True

    def _close_sheet(self):
        self.sheet_open = False

    # ---- App interface -----------------------------------------------------------------------
    def element(self):
        return self.app_el

    def windows(self):
        return [self.window]

    def focused_window(self):
        return self.window

    def menubar(self):
        return self.menubar

    def wait(self, s):
        pass

    def escape(self):
        if self.open_menus:
            self._close_menus()
        elif self.popup_open:
            self.popup_open = False
        elif self.sheet_open:
            self.sheet_open = False

    def key(self, spec):
        self.pressed.append(f"key:{spec}")
        if spec == "escape":
            self.escape()
