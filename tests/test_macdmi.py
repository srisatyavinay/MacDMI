import json

import pytest

from macdmi import graph as G
from macdmi.crawler import crawl
from macdmi.dmi import DMI
from macdmi.extract import render, snapshot
from macdmi.safety import is_destructive
from macdmi.tools import Toolset
from fakeui import FakeApp


@pytest.fixture(scope="module")
def model():
    app = FakeApp()
    g = crawl(app, log=lambda *_: None)
    return g, G.build_forest(g)


def by_label(g, label, role=None):
    hits = [i for i, n in g["nodes"].items() if n["label"] == label and (role is None or n["role"] == role)]
    assert len(hits) == 1, (label, hits)
    return hits[0]


# ---- extraction -----------------------------------------------------------
def test_ids_stable_across_relaunch():
    a, b = FakeApp(), FakeApp()
    a.launch(); b.launch(); b.relaunch()
    assert list(snapshot(a).controls) == list(snapshot(b).controls)


def test_ids_unique_and_apple_menu_skipped():
    s = snapshot(FakeApp())
    assert len(s.controls) == len(set(s.controls))
    assert "Apple" not in {c.label for c in s.controls.values()}
    assert "Shut Down…" not in {c.label for c in s.controls.values()}


def test_visible_only_hides_closed_menus():
    app = FakeApp()
    closed = render(snapshot(app), visible_only=True)
    assert "Format" in closed and "Bold" not in closed
    app.open_menus = {"Format", "Format/Font"}
    assert "Bold" in render(snapshot(app), visible_only=True)


# ---- safety ---------------------------------------------------------------
def test_safety_is_role_aware():
    assert is_destructive("Save…", "MenuItem") and is_destructive("Quit TextEdit", "MenuItem")
    assert not is_destructive("Open and Save", "RadioButton")
    assert not is_destructive("Bold", "MenuItem")


# ---- crawler + forest -----------------------------------------------------
def test_crawl_never_presses_destructive():
    app = FakeApp()
    crawl(app, log=lambda *_: None)
    assert app.saved == 0
    assert not any(p in ("Quit TextEdit", "Close", "Open…", "Save…") for p in app.presses)


def test_crawl_finds_dialog_controls_and_tabs(model):
    g, _ = model
    labels = {n["label"] for n in g["nodes"].values()}
    assert {"Plain text", "Add .txt extension", "Size"} <= labels
    assert {s["label"] for s in g["meta"]["skipped"]} >= {"Save…", "Open…", "Close", "Quit TextEdit"}
    assert g["meta"]["forest_errors"] == []


def test_forest_paths(model):
    g, f = model
    names = lambda cid: [g["nodes"][s]["label"] for s in f["path"][cid]]
    assert names(by_label(g, "Bold")) == ["Format", "Font"]
    assert names(by_label(g, "Plain text")) == ["TextEdit", "Settings…"]
    assert names(by_label(g, "Add .txt extension")) == ["TextEdit", "Settings…", "Open and Save"]
    assert G.validate(g, f) == []


def test_forest_one_parent_even_with_alternate_routes():
    g = {"nodes": {k: {"label": k, "role": "MenuItem", "kind": "menu"} for k in "abcd"},
         "edges": [{"src": "a", "dst": "b", "kind": "reveal"}, {"src": "a", "dst": "c", "kind": "reveal"},
                   {"src": "b", "dst": "d", "kind": "reveal"}, {"src": "c", "dst": "d", "kind": "reveal"},
                   {"src": "d", "dst": "a", "kind": "reveal"}]}
    f = G.build_forest(g)
    assert f["via"]["d"]["src"] == "b"          # deterministic tie-break
    assert f["alt_paths"]["d"] == [["a", "c"]]  # alternative kept as fallback
    assert G.validate(g, f) == []


# ---- DMI ------------------------------------------------------------------
def make(model):
    app = FakeApp(); app.launch()
    g, f = model
    return app, DMI(app, f, g), g


def test_set_state_navigates_and_is_idempotent(model):
    app, dmi, g = make(model)
    bold = by_label(g, "Bold")
    assert dmi.set_state(bold, True)["checked"] is True and app.bold
    n = len(app.presses)
    dmi.set_state(bold, True)  # already on: no further press of Bold
    assert app.presses.count("Bold") == 1 and app.bold


def test_set_state_through_settings_dialog(model):
    app, dmi, g = make(model)
    r = dmi.declare([{"set_state": by_label(g, "Plain text"), "value": True},
                     {"set_state": by_label(g, "Add .txt extension"), "value": True}])
    assert all(x["ok"] for x in r), r
    assert app.plain and app.txt_ext


def test_access_reports_opened_window(model):
    app, dmi, g = make(model)
    r = dmi.access(by_label(g, "Show Fonts…"))
    assert r["opened"] == ["Fonts"] and app.fonts_open


def test_observe_without_side_effects(model):
    app, dmi, g = make(model)
    app.align = "center"
    assert dmi.observe(by_label(g, "Center"))["checked"] is True
    assert dmi.observe(by_label(g, "Align Left"))["checked"] is False


def test_structured_errors(model):
    app, dmi, g = make(model)
    r = dmi.declare([{"access": by_label(g, "Underline")}])
    assert r[0]["error"]["code"] == "NOT_ENABLED"
    r = dmi.declare([{"access": by_label(g, "Save…")}])
    assert r[0]["error"]["code"] == "DESTRUCTIVE_BLOCKED" and app.saved == 0
    r = dmi.declare([{"observe": "deadbeef"}])
    assert r[0]["error"]["code"] == "NOT_FOUND"
    app.align = "center"
    r = dmi.declare([{"set_state": by_label(g, "Center"), "value": False}])
    assert r[0]["error"]["code"] == "VERIFY_FAILED"  # radio-style item cannot be switched off


def test_declare_stops_at_first_failure(model):
    app, dmi, g = make(model)
    r = dmi.declare([{"access": by_label(g, "Underline")}, {"set_state": by_label(g, "Bold"), "value": True}])
    assert len(r) == 1 and not app.bold


def test_text_field_set_state(model):
    app, dmi, g = make(model)
    text = next(i for i, n in snapshot(app).controls.items() if n.role == "TextArea")
    assert dmi.set_state(text, "hello")["value"] == "hello" and app.text == "hello"


# ---- tool-sets ------------------------------------------------------------
def test_imperative_vs_declarative_call_counts(model, tmp_path):
    """The point of the project: same goal, fewer model-visible steps."""
    g, f = model
    G.save(tmp_path, g, f)
    bold = by_label(g, "Bold")

    imp = FakeApp(); imp.launch()
    ts = Toolset(imp, "imp")
    calls = 0
    tree = ts.call("get_tree", {}); calls += 1
    assert "Bold" not in tree                      # menus collapsed
    for label in ("Format", "Font", "Bold"):       # agent must open each level and re-read
        cid = by_label(g, label, "MenuBarItem" if label == "Format" else "MenuItem")
        assert ts.call("click", {"id": cid}) == "ok"; calls += 1
        if label != "Bold":
            assert label in ts.call("get_tree", {}); calls += 1
    assert imp.bold and calls == 6

    dec = FakeApp(); dec.launch()
    ts = Toolset(dec, "dmi", tmp_path)
    assert "Bold" in ts.call("get_model", {})
    out = json.loads(ts.call("declare", {"declarations": [{"set_state": bold, "value": True}]}))
    assert out[0]["ok"] and dec.bold                # 2 model-visible calls instead of 6


def test_forest_mode_adds_outline_only(model, tmp_path):
    g, f = model
    G.save(tmp_path, g, f)
    app = FakeApp(); app.launch()
    t = Toolset(app, "forest", tmp_path).call("get_tree", {})
    assert "via Format > Font" in t
    assert [s["name"] for s in Toolset(app, "forest", tmp_path).specs()] == \
           [s["name"] for s in Toolset(app, "imp").specs()]


# ---- agent loop (stub LLM) ------------------------------------------------
def test_agent_loop_metrics_with_stub_client(model, tmp_path):
    import sys
    from pathlib import Path
    from types import SimpleNamespace as NS
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
    from agent import run_agent

    g, f = model
    G.save(tmp_path, g, f)
    bold = by_label(g, "Bold")
    script = [
        [NS(type="tool_use", id="t1", name="declare", input={"declarations": [{"set_state": bold, "value": True}]})],
        [NS(type="text", text="DONE bolded")],
    ]

    class Stub:
        def __init__(self):
            self.messages = self
            self.i = 0

        def create(self, **kw):
            blocks = script[self.i]; self.i += 1
            return NS(content=blocks, usage=NS(input_tokens=100, output_tokens=10), stop_reason="x")

    app = FakeApp(); app.launch()
    m = run_agent(Stub(), "stub", Toolset(app, "dmi", tmp_path), "bold it", "Fake")
    assert app.bold and m["llm_calls"] == 2 and m["tool_calls"] == 1 and m["finished"]
    assert m["input_tokens"] == 200 and m["error_codes"] == []


def test_lazy_menu_marks_still_verify(model):
    """TextEdit refreshes menu check marks only while the menu is open; read-back must reopen the menu."""
    g, f = model
    app = FakeApp(lazy_marks=True); app.launch()
    dmi = DMI(app, f, g)
    bold = by_label(g, "Bold")
    r = dmi.declare([{"set_state": bold, "value": True}])
    assert r[0]["ok"] and r[0]["checked"] and app.bold
    assert dmi.observe(bold)["checked"] is True
    assert dmi.declare([{"set_state": bold, "value": False}])[0]["ok"] and not app.bold
