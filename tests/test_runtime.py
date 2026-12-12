"""Snapshot, crawler, executor, interfaces, agent loop, checks and analysis against the fake app."""
import json
from collections import Counter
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


def test_crawl_resume_skips_probed_candidates(app):
    """A resumed context skips the top-level candidates an earlier run probed and keeps its graph."""
    cfg = CrawlConfig(blocklist=[r"Save( As)?…?", r"Print…?"], excluded_submenus=[], max_depth=3, settle=0, budget_s=60)
    first = Crawler(app, cfg, app.reset_state, log=lambda *_: None)
    s1 = first.crawl_context("default")
    done = Counter((p["name"], p["role"]) for p in s1["probe_log"] if p["depth"] == 1)
    second = Crawler(app, cfg, app.reset_state, log=lambda *_: None)
    second.ung, second.observed, second.blocked = first.ung, first.observed, first.blocked
    n = sum(done.values())
    s2 = second.crawl_context("default", done)
    assert n > 0 and s2["skipped_done"] == n and s2["probes"] == 0


def test_full_path_enters_shared_subtree_and_contexts_tagged():
    """reach() needs a root-to-node path through a reference stub; tag_contexts ties nodes to the
    contexts whose start screen holds their root control (menu-bar roots: any context)."""
    from macdmi.model.build import tag_contexts
    from macdmi.model.forest import ROOT, build_forest
    from macdmi.model.serialize import build_id_map, entry_ref_data
    from macdmi.runtime.executor import Topology
    edges = {ROOT: ["A", "B", "M"], "A": ["D"], "B": ["D"], "D": ["x", "y"], "x": [], "y": [], "M": ["m"], "m": []}
    ung = {"nodes": {u: {"name": u, "control_type": "Button"} for u in edges}, "edges": edges}
    ung["nodes"][ROOT] = {"name": "Root", "control_type": "Root"}
    tag_contexts(ung, [{"name": "shape", "baseline": ["A", "B"]}, {"name": "text", "baseline": ["B"]}])
    assert ung["nodes"]["x"]["contexts"] == ["shape", "text"] and ung["nodes"]["m"]["contexts"] == []
    forest = build_forest(ung, threshold=2)
    ids = build_id_map(forest)
    topo = Topology(None, forest, ids, entry_ref_data(forest, ids), "", [], {"shape": "a shape is selected"})
    x = next(u for u, n in forest["nodes"].items() if n["original_node_id"] == "x")
    path = [forest["nodes"][u]["original_node_id"] for u in topo.full_path(x)]
    assert path[0] in ("A", "B") and path[-2:] == ["D", "x"]
    assert "a shape is selected" in topo.hint(x)


def test_interrupted_attempt_is_set_aside(tmp_path):
    """An externally quit app: the attempt's log lines and folder are relabelled, other runs untouched."""
    from macdmi.eval.runner import set_aside
    (tmp_path / "runs" / "r1").mkdir(parents=True)
    (tmp_path / "calls.jsonl").write_text('{"run_id": "r1", "cost": 1}\n{"run_id": "r2", "cost": 2}\n')
    assert set_aside(tmp_path, "r1", "interrupted1") == "r1__interrupted1"
    ids = [json.loads(l)["run_id"] for l in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert ids == ["r1__interrupted1", "r2"] and (tmp_path / "runs" / "r1__interrupted1").exists()


def test_host_reassignments_are_capped(app, executor, tmp_path):
    """A HostAgent that keeps re-assigning an impossible sub-task ends the run after MAX_REASSIGN."""
    from macdmi.agent.agents import MAX_REASSIGN, JsonlLog, RunContext, run_task
    from macdmi.agent.llm import ScriptedLLM
    host = {"Observation": "", "Thought": "", "CurrentSubtask": "x", "Message": [], "Status": "ASSIGN"}
    fail = {"Observation": "", "Thought": "", "Actions": [], "Status": "FAIL", "Plan": "", "Comment": ""}
    llm = ScriptedLLM([host] + [fail, host] * (MAX_REASSIGN + 1))
    ctx = RunContext("r3", app, "Fake", "s1", llm, tmp_path / "run", JsonlLog(tmp_path / "c.jsonl"),
                     JsonlLog(tmp_path / "a.jsonl"), screenshots=False)
    out = run_task(ctx, "x")
    assert out["end_status"] == "REASSIGN_CAP" and out["steps"] == 1 + 2 * (MAX_REASSIGN + 1)


def test_control_list_values_and_empty_cells():
    """datavalue as UFO2 (on/off, scroll %, text); runs of empty cells compressed to (address, label)."""
    from types import SimpleNamespace
    from macdmi.agent.observation import Observation, datavalue
    mk = lambda role, value: SimpleNamespace(role=role, value=value)
    assert datavalue(mk("AXCheckBox", 1)) == "on" and datavalue(mk("AXScrollBar", 0.25)) == "25%"
    assert datavalue(mk("AXPopUpButton", "Helvetica  Neue")) == "Helvetica Neue" and datavalue(mk("AXButton", "x")) == ""
    info = [{"label": "A", "control_text": "B2", "control_type": "Cell", "datavalue": "2.5"},
            {"label": "B", "control_text": "C2", "control_type": "Cell", "datavalue": ""},
            {"label": "C", "control_text": "D2", "control_type": "Cell", "datavalue": ""},
            {"label": "D", "control_text": "bold", "control_type": "CheckBox", "datavalue": "off"}]
    text = Observation({}, info).control_text().splitlines()
    assert text == ['{label: "A", control_text: "B2", control_type: "Cell", datavalue: "2.5"}',
                    'empty cells (control_text, label): ("C2", "B"), ("D2", "C")',
                    '{label: "D", control_text: "bold", control_type: "CheckBox", datavalue: "off"}']


def test_core_marks_cut_children():
    """A collapsed node keeps a "..." child in the core text, so the model knows further_query has more."""
    from macdmi.model.forest import ROOT, build_forest
    from macdmi.model.prune import core_topology
    from macdmi.model.serialize import SerializeConfig, build_id_map, serialize
    edges = {ROOT: ["font"], "font": ["a", "b"], "a": [], "b": []}
    forest = build_forest({"nodes": {u: {"name": u, "control_type": "PopUpButton"} for u in edges}, "edges": edges}, 50)
    core = core_topology(forest, 6, {"font"})
    text = serialize(core, build_id_map(forest), SerializeConfig({}, frozenset(), 30))
    assert "[...]" in text and "a_" not in text


def test_further_query_result_reaches_next_prompt_in_full(app, executor, tmp_path):
    """The step history truncates results; a further_query answer must reach the next call in full."""
    from macdmi.agent.agents import JsonlLog, RunContext, run_task
    from macdmi.agent.llm import ScriptedLLM
    from macdmi.model.serialize import SerializeConfig
    host = {"Observation": "", "Thought": "", "CurrentSubtask": "x", "Message": [], "Status": "ASSIGN"}
    q = {"Function": "further_query", "ControlLabel": "", "Args": json.dumps({"ids": [-1]})}
    step = lambda acts, st: {"Observation": "", "Thought": "", "Actions": acts, "Status": st, "Plan": "", "Comment": ""}
    llm = ScriptedLLM([host, step([q], "CONTINUE"), step([], "FINISH"), {**host, "Status": "FINISH"}])
    ctx = RunContext("r4", app, "Fake", "s3", llm, tmp_path / "run", JsonlLog(tmp_path / "c.jsonl"),
                     JsonlLog(tmp_path / "a.jsonl"), executor=executor, screenshots=False,
                     serialize_cfg=SerializeConfig({}, frozenset(), 30))
    run_task(ctx, "x")
    structure = json.loads((tmp_path / "a.jsonl").read_text().splitlines()[0])["result"]["structure"]
    assert structure and structure in llm.calls[2][1]  # the second AppAgent call's user text


# ---- S4: retrieved forest slice (our extension) -------------------------------------------------------
def test_retriever_ranks_leaves_with_paths_and_skips_blocked(executor):
    from macdmi.runtime.retrieve import HashEmbedder, Retriever
    r = Retriever(executor.topo, HashEmbedder(), cache_dir=None)
    edges, nodes = executor.topo.forest["edges"], executor.topo.forest["nodes"]
    assert all(not edges.get(u) for u in r.uids) and "Save" not in {nodes[u]["name"] for u in r.uids}
    hits, info = r.search("Bold", 3)
    assert hits[0][0] == fid(executor, "Bold") and info["cost"] == 0.0
    line = r.render(hits[0][0])
    assert line.startswith("Bold(MenuItem)") and f"Format_{fid(executor, 'Format')}" in line
    hits, info = r.search("Turn on columns, and make it bold", 2)  # one slot per clause, round-robin
    assert info["clauses"] == ["Turn on columns", "make it bold"]
    assert {fid(executor, "Columns"), fid(executor, "Bold")} <= {i for i, _ in r.search("columns and bold", 4)[0]}


def test_s4_agent_retrieves_searches_and_visits(app, executor, tmp_path):
    from macdmi.agent.agents import RETRIEVED, JsonlLog, RunContext, run_task
    from macdmi.agent.llm import ScriptedLLM
    from macdmi.runtime.retrieve import HashEmbedder, Retriever
    host = {"Observation": "", "Thought": "", "CurrentSubtask": "turn on Columns", "Message": [], "Status": "ASSIGN"}
    step = lambda acts, st: {"Observation": "", "Thought": "", "Actions": acts, "Status": st, "Plan": "", "Comment": ""}
    search = {"Function": "search_controls", "ControlLabel": "", "Args": json.dumps({"query": "Bold"})}
    visit = {"Function": "visit", "ControlLabel": "", "Args": json.dumps({"target_funcs": [{"id": fid(executor, "Columns")}]})}
    llm = ScriptedLLM([host, step([search], "CONTINUE"), step([visit], "CONTINUE"), step([], "FINISH"),
                       {**host, "Status": "FINISH"}])
    ctx = RunContext("r5", app, "Fake", "s4", llm, tmp_path / "run", JsonlLog(tmp_path / "c.jsonl"),
                     JsonlLog(tmp_path / "a.jsonl"), executor=executor, screenshots=False,
                     retriever=Retriever(executor.topo, HashEmbedder(), cache_dir=None),
                     retrievals=JsonlLog(tmp_path / "r.jsonl"))
    out = run_task(ctx, "Turn on columns")
    assert out["end_status"] == "FINISH" and app.columns == 1
    first, second = llm.calls[1][1], llm.calls[2][1]
    assert f"## {RETRIEVED}" in first and 'Search "turn on Columns"' in first and "Columns(" in first
    assert 'Search "Bold"' not in first and 'Search "Bold"' in second
    assert "Navigation forest of Fake (retrieved)" in llm.calls[1][0] and "Root_" not in llm.calls[1][0]
    queries = [json.loads(l)["query"] for l in (tmp_path / "r.jsonl").read_text().splitlines()]
    assert queries == ["turn on Columns", "Bold"]
    calls = [json.loads(l) for l in (tmp_path / "c.jsonl").read_text().splitlines()]
    assert calls[1]["sections"]["topology"] == 0 and calls[1]["sections"][f"user:{RETRIEVED}"] > 0


def test_s4_prompt_and_api_gating(app):
    from macdmi.agent.actions import ActionRunner
    from macdmi.agent.prompts import app_system, host_system
    s3, s4 = app_system("Fake", "s3", "Root_1[]", "{}"), app_system("Fake", "s4")
    assert "search_controls" in s4 and "search_controls" not in s3
    assert "core topology" not in s4 and 'node marked "..."' not in s4 and 'node marked "..."' in s3
    assert "Root_1[]" not in s4 and "visit interface" in host_system("Fake", "s4")
    assert "unavailable" in ActionRunner(app, "s3").check_turn([{"Function": "search_controls"}])
    assert ActionRunner(app, "s4").check_turn([{"Function": "search_controls"}]) is None


# ---- prompt v2 and the multi-surface Numbers plan -------------------------------------------------------
def test_prompt_v2_adds_upstream_examples_and_rules_v1_unchanged():
    import hashlib
    from macdmi.agent import prompts as p
    v1_sha = hashlib.sha256((p.APP_SYSTEM + p.HOST_SYSTEM + p.GUI_APIS + p.DMI_APIS + p.DMI_RULES).encode()).hexdigest()[:16]
    assert v1_sha == "93037461ddd6ec6b"  # the prompts of sweep main1
    for s in ("s1", "s2", "s3", "s4"):
        v1, v2 = p.app_system("Fake", s, "Root_1[]", "{}"), p.app_system("Fake", s, "Root_1[]", "{}", "v2")
        assert "## Examples" not in v1 and v2.startswith(v1.split("## Rules")[0]) and v2.endswith(p.APP_EXAMPLES)
        assert (p.VISIT_RULES_UPSTREAM in v2) == (s in ("s3", "s4")) and p.VISIT_RULES_UPSTREAM not in v1
    assert not any(a in p.APP_EXAMPLES for a in ("Pages", "Numbers", "Keynote"))  # no task solution leaks


def test_numbers_ms_plan_and_tasks():
    from macdmi.eval.checks import holds
    from macdmi.eval.runner import MULTI_TASKS, plan_runs
    from macdmi.eval.tasks import load_tasks
    runs = plan_runs("numbers_ms", MULTI_TASKS)
    assert len(runs) == 36 and {r[1] for r in runs} == {"s1", "s3", "s4"} and {r[2] for r in runs} == {"terra", "luna"}
    tasks = {t["id"]: t for t in load_tasks()[1]}
    assert all(tasks[t]["tier"] == "multi-surface" and tasks[t]["extra"] and len(tasks[t]["check"]) >= 3 for t in MULTI_TASKS)
    assert holds("all_num_eq", "14.0, 14", 14) and not holds("all_num_eq", "14.0, 12.0", 14)


def test_complex_and_main_s4_plans_skip_dropped_task():
    from macdmi.eval.runner import COMPLEX_TASKS, SMALL_TASKS, plan_runs
    from macdmi.eval.tasks import load_tasks
    tasks = {t["id"]: t for t in load_tasks()[1]}
    assert all(tasks[t]["tier"] == "multi-surface" and tasks[t]["extra"] for t in COMPLEX_TASKS) and len(COMPLEX_TASKS) == 18
    assert len(plan_runs("complex", COMPLEX_TASKS)) == 18 * 4 * 3
    assert len(plan_runs("final_complex", COMPLEX_TASKS)) == 18 * 16  # S1-S4, Terra x2 + Luna x2
    from macdmi.eval.runner import SIMPLE_TASKS
    assert len(SIMPLE_TASKS) == 12 and all(not tasks[t].get("extra") and not tasks[t].get("osworld") for t in SIMPLE_TASKS)
    old = [t for t, x in tasks.items() if not x.get("extra") and not x.get("dropped")]
    assert "numbers_freeze_ab" not in old and len(old) == 19
    runs = plan_runs("main_s4", old)
    assert len(runs) == 19 * 3 + len(SMALL_TASKS) - 1 and {r[1] for r in runs} == {"s4"}
