"""Snapshot, crawler, executor, interfaces, agent loop, checks and analysis against the fake app."""
import json
from pathlib import Path

import pytest

from fakeax import FakeApp
from macdmi.ax import input as inp
from macdmi.ax.snapshot import snapshot, topmost
from macdmi.model.build import publish
from macdmi.model.crawl import CrawlConfig, Crawler, reachable
from macdmi.model.forest import ROOT

CFG = {"threshold": 50, "core_depth": 6, "desc_length": 30, "collapse": [],
       "marked_types": {"TextArea": "Edit", "CheckBox": "CheckBox", "RadioButton": "RadioButton"},
       "container_types": ["MenuBarItem", "MenuItem", "PopUpButton", "RadioButton", "Button", "Group"]}


@pytest.fixture
def app(monkeypatch):
    a = FakeApp()
    monkeypatch.setattr(inp, "press_keys", lambda pid, spec, repeat=1: a.key(spec))
    monkeypatch.setattr("time.sleep", lambda s: None)
    return a


def crawl(app):
    cfg = CrawlConfig(blocklist=[r"Save( As)?…?", r"Print…?"], excluded_submenus=[], max_depth=3, settle=0, budget_s=60)
    c = Crawler(app, cfg, app.reset_state, log=lambda *_: None)
    c.crawl_context("default")
    return c


def by_name(ung, name, ctype=None):
    hits = [u for u, n in ung["nodes"].items() if n["name"] == name and (ctype is None or n["control_type"] == ctype)]
    assert len(hits) == 1, (name, hits)
    return hits[0]


# ---- snapshot ---------------------------------------------------------------------------------
def test_identifiers_follow_the_paper_and_are_stable(app):
    ids = [c.uid for c in snapshot(app.element())]
    assert ids == [c.uid for c in snapshot(app.element())]
    zoom = next(c for c in snapshot(app.element()) if c.name == "Zoom")
    assert zoom.uid == "(zoom)|PopUpButton|(docwin)/Fake"
    bold = next(c for c in snapshot(app.element(), closed_menus=True) if c.name == "Bold")
    assert bold.uid.startswith("Bold|MenuItem|")  # selector-style identifiers ("toggleBold:") are not used


def test_closed_menus_hidden_and_chrome_skipped(app):
    names = {c.name for c in snapshot(app.element())}
    assert "Bold" not in names and "Format" in names
    assert not any(c.subrole == "AXCloseButton" for c in snapshot(app.element()))
    assert "Bold" in {c.name for c in snapshot(app.element(), closed_menus=True)}


def test_topmost_is_the_sheet_when_open(app):
    app.sheet_open = True
    top = topmost(snapshot(app.element()))
    assert {c.surface for c in top} == {"sheet", "menubar"}


# ---- crawler + forest -------------------------------------------------------------------------
def test_crawl_builds_reveal_edges_and_blocks(app):
    c = crawl(app)
    ung = reachable(c.ung)
    e = ung["edges"]
    assert by_name(ung, "Columns") in e[by_name(ung, "Layout")]          # tab reveals its pane
    assert by_name(ung, "50%") in e[by_name(ung, "Zoom")]               # popup reveals its menu
    assert by_name(ung, "Autosave") in e[by_name(ung, "Settings…")]     # "…" opener reveals a sheet
    assert by_name(ung, "Bold") in e[by_name(ung, "Font", "MenuItem")]  # menus read structurally
    assert by_name(ung, "Zoom") in e[ROOT]
    assert "Save" not in {n["name"] for n in ung["nodes"].values()}
    assert {b["name"] for b in c.blocked.values()} == {"Save", "Print…"}
    stats = c.meta["contexts"][0]
    assert stats["restore_reset"] == 0 and stats["probes"] >= 3
    pub = publish(ung, CFG)
    assert "Columns(CheckBox)" in pub["core_text"]


# ---- executor ---------------------------------------------------------------------------------
@pytest.fixture
def executor(app, tmp_path):
    from macdmi.model.build import write_topology
    from macdmi.runtime.executor import Executor, Topology
    c = crawl(app)
    ung = reachable(c.ung)
    pub = publish(ung, CFG)
    write_topology(tmp_path, ung, pub, {}, c.observed)
    app.reset_state()
    return Executor(app, Topology.load(tmp_path, [r"Save( As)?…?"]), timeout=0.01, settle=0)


def fid(ex, name):
    return next(ex.topo.id_map[u] for u, n in ex.topo.forest["nodes"].items() if n["name"] == name and not n.get("is_ref"))


def test_visit_navigates_hidden_control(app, executor):
    r = executor.visit(json.dumps([{"id": fid(executor, "Columns")}]))
    assert r["ok"], r
    assert app.columns == 1 and app.tab == "Layout"
    assert r["results"][0]["pressed"] == ["Layout", "Columns"]


def test_visit_menu_path_and_reverse_search(app, executor):
    r = executor.visit([{"id": fid(executor, "Bold")}])
    assert r["ok"] and app.bold == 1
    assert r["results"][0]["path"] == ["Format", "Font", "Bold"]
    app.tab = "Layout"; app._sync_tabs()
    r = executor.visit([{"id": fid(executor, "Columns")}])
    assert r["results"][0]["pressed"] == ["Columns"]  # deepest visible step: no navigation needed


def test_visit_closes_overlay_that_hides_the_path(app, executor):
    app.sheet_open = True
    r = executor.visit([{"id": fid(executor, "50%")}])
    assert r["ok"], r
    assert app.zoom == "50%" and not app.sheet_open and r["results"][0]["closed"] == 1


def test_visit_drops_navigation_targets_and_reports_errors(executor):
    r = executor.visit([{"id": fid(executor, "Layout")}])
    assert r["ok"] and r["results"] == [] and r["dropped"][0]["name"] == "Layout"
    assert executor.visit("[{\"id\": 99999}]")["error"]["code"] == "PARSE_ERROR"
    assert executor.visit("not json")["error"]["code"] == "PARSE_ERROR"


# ---- interfaces -------------------------------------------------------------------------------
def test_interfaces_toggle_and_paragraphs(app):
    from macdmi.runtime import interfaces as I
    assert I.call("set_toggle_state", [app.shadow], on=True)["ok"] and app.shadow.a["AXValue"] == 1
    assert I.call("set_toggle_state", [app.shadow], on=True)["state"] is True  # idempotent
    r = I.call("select_paragraphs", [app.body], start=2, end=3)
    assert r["ok"], r
    assert I.call("select_paragraphs", [app.body], start=4)["error"]["code"] == "OUT_OF_RANGE"
    assert I.call("select_lines", [app.body], start=1)["error"]["code"] == "UNSUPPORTED"  # no AXRangeForLine
    assert I.call("set_texts", [app.body], text="x")["ok"]


# ---- agent loop ---------------------------------------------------------------------------------
def test_agent_one_shot_visit_counts_four_steps(app, executor, tmp_path):
    from macdmi.agent.agents import JsonlLog, RunContext, run_task
    from macdmi.agent.llm import ScriptedLLM
    host = {"Observation": "", "Thought": "", "CurrentSubtask": "turn on columns", "Message": [], "Status": "ASSIGN"}
    act = lambda acts, st: {"Observation": "", "Thought": "t", "Actions": acts, "Status": st, "Plan": "", "Comment": "c"}
    visit = {"Function": "visit", "ControlLabel": "", "Args": json.dumps({"target_funcs": [{"id": fid(executor, "Columns")}]})}
    llm = ScriptedLLM([host, act([visit], "CONTINUE"), act([], "FINISH"), {**host, "Status": "FINISH"}])
    ctx = RunContext("r1", app, "Fake", "s3", llm, tmp_path / "run", JsonlLog(tmp_path / "calls.jsonl"),
                     JsonlLog(tmp_path / "actions.jsonl"), topology_text=executor.topo.core_text, executor=executor,
                     screenshots=False)
    out = run_task(ctx, "Turn on columns")
    assert out["end_status"] == "FINISH" and out["steps"] == 4 and out["core_steps"] == 1
    assert app.columns == 1
    calls = [json.loads(l) for l in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert [c["agent"] for c in calls] == ["host", "app", "app", "host"]
    assert calls[1]["sections"]["topology"] > 0
    acts = [json.loads(l) for l in (tmp_path / "actions.jsonl").read_text().splitlines()]
    assert acts[0]["function"] == "visit" and acts[0]["ok"]


def test_agent_rejects_visit_mixed_with_gui(app, executor, tmp_path):
    from macdmi.agent.agents import JsonlLog, RunContext, run_task
    from macdmi.agent.llm import ScriptedLLM
    host = {"Observation": "", "Thought": "", "CurrentSubtask": "x", "Message": [], "Status": "ASSIGN"}
    mixed = [{"Function": "visit", "ControlLabel": "", "Args": "{\"target_funcs\": []}"},
             {"Function": "keyboard_input", "ControlLabel": "", "Args": "{\"keys\": \"cmd+b\"}"}]
    llm = ScriptedLLM([host, {"Observation": "", "Thought": "", "Actions": mixed, "Status": "CONTINUE", "Plan": "", "Comment": ""},
                       {"Observation": "", "Thought": "", "Actions": [], "Status": "FAIL", "Plan": "", "Comment": ""},
                       {**host, "Status": "FAIL"}])
    ctx = RunContext("r2", app, "Fake", "s3", llm, tmp_path / "run", JsonlLog(tmp_path / "c.jsonl"),
                     JsonlLog(tmp_path / "a.jsonl"), executor=executor, screenshots=False)
    out = run_task(ctx, "x")
    assert out["end_status"] == "FAIL"
    act = json.loads((tmp_path / "a.jsonl").read_text().splitlines()[0])
    assert act["error"]["code"] == "TURN_REJECTED" and "key:cmd+b" not in app.pressed


def test_gui_only_setting_has_no_dmi_apis(app, tmp_path):
    from macdmi.agent.actions import ActionRunner
    r = ActionRunner(app, "s1")
    assert "unavailable" in r.check_turn([{"Function": "visit"}])
    assert r.check_turn([{"Function": "keyboard_input"}, {"Function": "click_input"}]) is None


# ---- checks & analysis -----------------------------------------------------------------------------
def test_check_ops():
    from macdmi.eval.checks import holds
    assert holds("contains", "HelveticaNeue-Bold", "Bold")
    assert holds("all_contain", "Courier, Courier-Bold", "Courier") and not holds("all_contain", "Courier, Arial", "Courier")
    assert holds("num_eq", "24.0", 24) and not holds("num_eq", "missing value", 24)
    assert holds("red", "65535, 0, 0", None) and not holds("red", "0, 0, 0", None)
    assert holds("equals", "currency", "currency")


def test_analysis_report_from_logs(tmp_path, monkeypatch):
    from macdmi.eval import analysis
    sweep = tmp_path / "results" / "s"
    sweep.mkdir(parents=True)
    runs, calls = [], []
    for task in ("t1", "t2"):
        for s, steps in (("s1", 9), ("s3", 4)):
            rid = f"{task}_{s}"
            runs.append({"run_id": rid, "task": task, "tier": "single-step", "setting": s, "model_key": "terra", "rep": 0,
                         "success": True, "steps": steps, "core_steps": steps - 3, "agent_seconds": 10.0 * steps,
                         "prompt_tokens": 1000 * steps, "completion_tokens": 100, "cost": 0.01 * steps})
            calls.append({"run_id": rid, "agent": "app", "prompt_tokens": 1000 + (500 if s == "s3" else 0),
                          "cached_tokens": 100, "latency_s": 2.0, "image_tokens_est": 300,
                          "sections": {"system": 200, "topology": 450 if s == "s3" else 0}})
    (sweep / "runs.jsonl").write_text("\n".join(map(json.dumps, runs)))
    (sweep / "calls.jsonl").write_text("\n".join(map(json.dumps, calls)))
    monkeypatch.setattr(analysis, "ROOT_DIR", tmp_path)
    path = analysis.report(["s"], tmp_path / "rep", tmp_path / "topologies")
    md = path.read_text()
    assert "100.0% (2/2)" in md and "| GPT-6.1 Terra (medium) | 2 | 6.00 | – | 1.00 |" in md
    assert "90.0% of that is the navigation topology" in md
    assert (tmp_path / "rep" / "F1_success.png").exists() and (tmp_path / "rep" / "F2_core_steps.png").exists()
