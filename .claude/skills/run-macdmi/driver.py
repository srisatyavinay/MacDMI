"""Agent driver for poking a live macOS app through MacDMI's AX layer.

Stateless CLI: every call re-resolves the app by bundle id, so it can be run repeatedly
from a shell. Elements are addressed by dotted child-index paths from the application
element (e.g. "0.3.1" = app.children[0].children[3].children[1]); `tree`/`find` print them.

  launch  BUNDLE [FILE]            open the app (optionally a document), wait for a window
  windows BUNDLE                   list AX windows
  tree    BUNDLE [PATH] [-d DEPTH] indented subtree with paths, roles, labels, actions
  find    BUNDLE TEXT [--role R]   paths of elements whose title/desc/value/id contain TEXT
  press   BUNDLE PATH [-a ACTION]  perform an AX action (default AXPress)
  set     BUNDLE PATH VALUE        set AXValue (string)
  ss      BUNDLE OUT.png [-w N]    screenshot the app's N-th on-screen window (front = 0)
  quit    BUNDLE [--force]         terminate (force skips save prompts)

Run with the repo venv: .venv/bin/python .claude/skills/run-macdmi/driver.py ...
"""
import argparse
import subprocess
import sys
import time

from AppKit import NSRunningApplication
from ApplicationServices import AXUIElementPerformAction, AXUIElementSetAttributeValue, kAXErrorSuccess
from Quartz import CGWindowListCopyWindowInfo, kCGNullWindowID, kCGWindowListOptionOnScreenOnly

from macdmi.ax.element import AXError, Element, require_trusted

LABEL_ATTRS = ("AXTitle", "AXDescription", "AXValue", "AXIdentifier")


def safe(el: Element, name: str):
    """Attribute for display; AX failures are shown, not raised (diagnostic tool only)."""
    try:
        return el.attr(name)
    except AXError as e:
        return f"!err{e.code}"


def label(el: Element) -> str:
    parts = []
    for a in LABEL_ATTRS:
        v = safe(el, a)
        if v is not None and str(v) != "":
            parts.append(f"{a[2:].lower()}={str(v)[:60]!r}")
    return " ".join(parts)


def line(el: Element, path: str) -> str:
    try:
        acts = [a for a in el.actions() if not a.startswith("AXScroll")]
    except AXError as e:
        acts = [f"!err{e.code}"]
    sub = safe(el, "AXSubrole")
    role = safe(el, "AXRole") + (f"/{sub}" if sub else "")
    return f"{path or '<app>'}  {role}  {label(el)}" + (f"  {acts}" if acts else "")


def children(el: Element) -> list[Element]:
    kids = safe(el, "AXChildren")
    return [Element(c) for c in kids] if isinstance(kids, (list, tuple)) or hasattr(kids, "count") else []


def resolve(app: Element, path: str) -> Element:
    el = app
    for i, step in enumerate(filter(None, path.split("."))):
        kids = children(el)
        if int(step) >= len(kids):
            sys.exit(f"path {path}: step {i} index {step} out of range ({len(kids)} children) - tree changed?")
        el = kids[int(step)]
    return el


def walk(el: Element, path: str, depth: int):
    yield el, path, depth
    if depth > 0:
        for i, c in enumerate(children(el)):
            yield from walk(c, f"{path}.{i}" if path else str(i), depth - 1)


def pid_of(bundle: str) -> int:
    apps = NSRunningApplication.runningApplicationsWithBundleIdentifier_(bundle)
    if not apps:
        sys.exit(f"{bundle} is not running")
    return apps[0].processIdentifier()


def cmd_launch(a):
    subprocess.run(["open", "-b", a.bundle, *([a.file] if a.file else [])], check=True)
    deadline = time.time() + a.timeout
    while time.time() < deadline:
        try:
            if Element.application(a.bundle).attr("AXWindows"):
                time.sleep(1)  # let the first window finish populating
                return cmd_windows(a)
        except (LookupError, AXError):
            pass
        time.sleep(0.5)
    sys.exit(f"no AX window for {a.bundle} after {a.timeout}s")


def cmd_windows(a):
    app = Element.application(a.bundle)
    kids = children(app)
    for w in map(Element, app.attr("AXWindows") or []):
        idx = kids.index(w) if w in kids else "?"
        print(f"{idx}  {safe(w, 'AXSubrole')}  title={safe(w, 'AXTitle')!r}  modal={safe(w, 'AXModal')}")


def cmd_tree(a):
    app = Element.application(a.bundle)
    root = resolve(app, a.path)
    n = 0
    for el, path, depth in walk(root, a.path, a.depth):
        print("  " * (a.depth - depth) + line(el, path))
        n += 1
        if n >= a.max:
            print(f"... truncated at {a.max} nodes (use --max)")
            break


def cmd_find(a):
    app = Element.application(a.bundle)
    needle = a.text.lower()
    for el, path, _ in walk(app, "", a.depth):
        if a.role and safe(el, "AXRole") != a.role:
            continue
        if any(needle in str(safe(el, x)).lower() for x in LABEL_ATTRS if safe(el, x) is not None):
            print(line(el, path))


def cmd_press(a):
    el = resolve(Element.application(a.bundle), a.path)
    err = AXUIElementPerformAction(el.ref, a.action)
    if err != kAXErrorSuccess:
        sys.exit(f"{a.action} failed: AX error {err}")
    print(f"{a.action} ok: {line(el, a.path)}")


def cmd_set(a):
    el = resolve(Element.application(a.bundle), a.path)
    err = AXUIElementSetAttributeValue(el.ref, "AXValue", a.value)
    if err != kAXErrorSuccess:
        sys.exit(f"set AXValue failed: AX error {err} (settable={el.is_settable('AXValue')})")
    print(f"set ok: {line(el, a.path)}")


def cmd_ss(a):
    pid = pid_of(a.bundle)
    wins = [w for w in CGWindowListCopyWindowInfo(kCGWindowListOptionOnScreenOnly, kCGNullWindowID)
            if w["kCGWindowOwnerPID"] == pid and w["kCGWindowLayer"] == 0]
    if a.window >= len(wins):
        sys.exit(f"{a.bundle} has {len(wins)} on-screen windows")
    r = subprocess.run(["screencapture", "-x", "-o", "-l", str(wins[a.window]["kCGWindowNumber"]), a.out])
    if r.returncode:
        sys.exit("screencapture failed - outside the Bash sandbox? Screen Recording granted?")
    print(a.out)


def cmd_quit(a):
    for app in NSRunningApplication.runningApplicationsWithBundleIdentifier_(a.bundle):
        app.forceTerminate() if a.force else app.terminate()
    print(f"{'force-' if a.force else ''}terminated {a.bundle}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("launch"); s.add_argument("bundle"); s.add_argument("file", nargs="?")
    s.add_argument("--timeout", type=float, default=60)
    s = sp.add_parser("windows"); s.add_argument("bundle")
    s = sp.add_parser("tree"); s.add_argument("bundle"); s.add_argument("path", nargs="?", default="")
    s.add_argument("-d", "--depth", type=int, default=3); s.add_argument("--max", type=int, default=400)
    s = sp.add_parser("find"); s.add_argument("bundle"); s.add_argument("text")
    s.add_argument("--role"); s.add_argument("-d", "--depth", type=int, default=25)
    s = sp.add_parser("press"); s.add_argument("bundle"); s.add_argument("path")
    s.add_argument("-a", "--action", default="AXPress")
    s = sp.add_parser("set"); s.add_argument("bundle"); s.add_argument("path"); s.add_argument("value")
    s = sp.add_parser("ss"); s.add_argument("bundle"); s.add_argument("out"); s.add_argument("-w", "--window", type=int, default=0)
    s = sp.add_parser("quit"); s.add_argument("bundle"); s.add_argument("--force", action="store_true")
    a = p.parse_args()
    if a.cmd != "quit":
        require_trusted()
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
