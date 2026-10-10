"""Driver for macdmi. Run from the repo root with the project venv:

    .venv/bin/python .claude/skills/run-macdmi/driver.py check
    .venv/bin/python .claude/skills/run-macdmi/driver.py selftest
    .venv/bin/python .claude/skills/run-macdmi/driver.py tree  com.apple.TextEdit [--keys cmd+n]
    .venv/bin/python .claude/skills/run-macdmi/driver.py bold  # live end-to-end demo on TextEdit
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "eval"))


def check():
    from macdmi.ax import trusted
    ok = trusted()
    print("accessibility trusted:", ok)
    if not ok:
        print("-> grant Accessibility to the app running this process; see docs/RUNNING.md section 2")
    return 0 if ok else 2


def selftest():
    """No permissions needed: unit tests + a declarative demo against the in-memory fake app."""
    r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT)
    from fakeui import FakeApp
    from macdmi import graph as G
    from macdmi.crawler import crawl
    from macdmi.dmi import DMI
    app = FakeApp()
    g = crawl(app, log=lambda *_: None)
    f = G.build_forest(g)
    bold = next(i for i, n in g["nodes"].items() if n["label"] == "Bold")
    print("path to Bold:", [g["nodes"][s]["label"] for s in f["path"][bold]])
    print(json.dumps(DMI(app, f, g).declare([{"set_state": bold, "value": True}]), ensure_ascii=False))
    print("fake app bold:", app.bold)
    return r.returncode


def tree(bundle, keys=None):
    from macdmi.ax import MacApp, trusted
    from macdmi.extract import render, snapshot
    if not trusted():
        return check()
    app = MacApp(bundle)
    app.launch()
    if keys:
        app.press_keys(keys)
        app.wait(0.8)
    print(render(snapshot(app)))
    return 0


def _textedit_rich():
    """TextEdit new docs in rich-text mode (Format > Font/Text are disabled in plain text); restored on exit."""
    from envs import textedit_rich
    from macdmi.ax import MacApp
    return textedit_rich(MacApp("com.apple.TextEdit"))


def crawl_textedit():
    from macdmi.ax import MacApp, trusted
    from macdmi import graph as G
    from macdmi.crawler import crawl
    if not trusted():
        return check()
    with _textedit_rich():
        app = MacApp("com.apple.TextEdit")
        app.quit(); app.launch(); app.press_keys("cmd+n"); app.wait(0.8)
        g = crawl(app, openers=["Settings…", "Show Fonts"])
    G.save(ROOT / "models" / "textedit", g, G.build_forest(g))
    print({k: v for k, v in g["meta"].items() if k != "skipped"}, "skipped:", len(g["meta"]["skipped"]))
    return 0


def bold():
    from macdmi.ax import MacApp, trusted
    from macdmi import graph as G
    from macdmi.dmi import DMI
    if not trusted():
        return check()
    model = ROOT / "models" / "textedit"
    if not (model / "graph.json").exists():
        print("crawl first: driver.py crawl-textedit")
        return 3
    with _textedit_rich():
        app = MacApp("com.apple.TextEdit")
        app.quit(); app.launch(); app.press_keys("cmd+n"); app.wait(0.8)
        app.type_text("hello"); app.press_keys("cmd+a"); app.wait(0.3)
        g, f = G.load(model)
        bid = next(i for i, n in g["nodes"].items() if n["label"] == "Bold" and n["role"] == "MenuItem")
        dmi = DMI(app, f, g)
        print(json.dumps(dmi.declare([{"set_state": bid, "value": True}]), ensure_ascii=False))
        print("observe:", json.dumps(dmi.observe(bid), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:] or ["selftest"]
    keys = rest[rest.index("--keys") + 1] if "--keys" in rest else None
    sys.exit({"check": check, "selftest": selftest, "bold": bold,
              "crawl-textedit": crawl_textedit, "tree": lambda: tree(rest[0], keys)}[cmd]())
