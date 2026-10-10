"""In-memory fake of a TextEdit-like app implementing the ax.py Node/App interfaces."""
from __future__ import annotations


class FakeNode:
    def __init__(self, role, title="", value=None, children=None, on_press=None, on_set=None,
                 enabled=True, selected=False, mark="", subrole=""):
        self.role, self.title, self.value = role, title, value
        self.identifier, self.subrole = "", subrole
        self.enabled, self.selected, self.mark = enabled, selected, mark
        self._children = children or []
        self._on_press, self._on_set = on_press, on_set

    def children(self):
        return self._children

    def actions(self):
        return ["AXPress"] if self._on_press else []

    def press(self):
        if not self.enabled:
            return False
        if self._on_press:
            self._on_press()
        return True

    def set_value(self, v):
        if self._on_set:
            self._on_set(v)
            return True
        return False

    def focus(self):
        return True


class FakeApp:
    bundle_id = "fake.textedit"

    def __init__(self, lazy_marks=False):
        self.lazy_marks = lazy_marks  # real macOS only refreshes menu marks while the menu is open
        self._marks: dict = {}
        self.reset()

    def reset(self):
        self.running = False
        self.bold = False
        self.align = "left"
        self.plain = False
        self.txt_ext = False
        self.saved = 0
        self.text = ""
        self.open_menus: set[str] = set()
        self.settings_open = False
        self.fonts_open = False
        self.tab = "New Document"
        self.presses: list[str] = []

    # ---- lifecycle -------------------------------------------------------
    def launch(self):
        self.running = True

    def quit(self):
        self.running = False

    def relaunch(self):
        self.reset()
        self.launch()

    def is_running(self):
        return self.running

    def activate(self):
        pass

    def wait(self, s):
        pass

    # ---- keyboard --------------------------------------------------------
    def press_keys(self, spec):
        self.presses.append(spec)
        if spec == "escape":
            if self.open_menus:
                self.open_menus.clear()
            elif self.fonts_open:
                self.fonts_open = False
            elif self.settings_open:
                self.settings_open = False

    def type_text(self, text):
        self.text += text

    # ---- tree ------------------------------------------------------------
    def _act(self, name, fn):
        def run():
            self.presses.append(name)
            fn()
            self.open_menus.clear()
        return run

    def _menu_item(self, title, fn=None, enabled=True, mark=False):
        if self.lazy_marks:
            if self.open_menus or title not in self._marks:
                self._marks[title] = mark
            mark = self._marks[title]
        return FakeNode("MenuItem", title, on_press=self._act(title, fn or (lambda: None)),
                        enabled=enabled, mark="✓" if mark else "")

    def _submenu(self, key, title, items):
        def open_():
            self.open_menus.add(key)
        return FakeNode("MenuItem", title, children=[FakeNode("Menu", children=items)],
                        on_press=open_, selected=key in self.open_menus)

    def _menubar(self):
        def bar(title, items):
            def open_():
                self.open_menus = {title}
            return FakeNode("MenuBarItem", title, children=[FakeNode("Menu", children=items)],
                            on_press=open_, selected=title in self.open_menus)

        def set_align(a):
            def f():
                self.align = a
            return f

        def toggle_bold():
            self.bold = not self.bold

        def open_settings():
            self.settings_open = True

        def open_fonts():
            self.fonts_open = True

        def save():
            self.saved += 1

        font = self._submenu("Format/Font", "Font", [
            self._menu_item("Bold", toggle_bold, mark=self.bold),
            self._menu_item("Underline", enabled=False),
            FakeNode("MenuItem", ""),  # separator
            self._menu_item("Show Fonts…", open_fonts),
        ])
        text = self._submenu("Format/Text", "Text", [
            self._menu_item("Align Left", set_align("left"), mark=self.align == "left"),
            self._menu_item("Center", set_align("center"), mark=self.align == "center"),
        ])
        return FakeNode("MenuBar", children=[
            FakeNode("MenuBarItem", "Apple", children=[FakeNode("Menu", children=[self._menu_item("Shut Down…")])]),
            bar("TextEdit", [self._menu_item("Settings…", open_settings), self._menu_item("Quit TextEdit")]),
            bar("File", [self._menu_item("New"), self._menu_item("Open…"), self._menu_item("Save…", save),
                         self._menu_item("Close")]),
            bar("Format", [font, text]),
        ])

    def _settings_window(self):
        def tab(name):
            def f():
                self.tab = name
            return FakeNode("RadioButton", name, value=1 if self.tab == name else 0,
                            selected=self.tab == name, on_press=f)

        def set_plain(v):
            self.plain = bool(v in (1, True, "1"))

        def toggle_plain():
            self.plain = not self.plain

        def toggle_ext():
            self.txt_ext = not self.txt_ext

        if self.tab == "New Document":
            body = [FakeNode("CheckBox", "Plain text", value=int(self.plain), on_press=toggle_plain)]
        else:
            body = [FakeNode("CheckBox", "Add .txt extension", value=int(self.txt_ext), on_press=toggle_ext)]
        return FakeNode("Window", "Settings", subrole="AXStandardWindow",
                        children=[FakeNode("Toolbar", children=[tab("New Document"), tab("Open and Save")])] + body)

    def roots(self):
        def set_text(v):
            self.text = v
        out = [self._menubar(),
               FakeNode("Window", "Untitled", subrole="AXStandardWindow",
                        children=[FakeNode("ScrollArea", children=[
                            FakeNode("TextArea", value=self.text, on_set=set_text)])])]
        if self.settings_open:
            out.append(self._settings_window())
        if self.fonts_open:
            out.append(FakeNode("Window", "Fonts", children=[
                FakeNode("TextField", "Size", value="12", on_set=lambda v: None)]))
        return out
