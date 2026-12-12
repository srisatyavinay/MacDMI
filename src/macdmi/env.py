"""Reset an app to a known state: quit, build a fixture document by AppleScript, open it, and apply
setup steps (shared by the crawler's contexts and the eval's tasks)."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from . import apple
from .ax import input as inp
from .ax.app import App
from .ax.snapshot import snapshot

APP_NAMES = {"com.apple.Pages": "Pages", "com.apple.Numbers": "Numbers", "com.apple.Keynote": "Keynote"}
DOC_EXT = {"com.apple.Pages": ".pages", "com.apple.Numbers": ".numbers", "com.apple.Keynote": ".key"}
# Fixture documents live on local disk: the repo is in iCloud Drive, and a document package that
# iCloud is still syncing fails to open ("The file format is invalid"), and the alert blocks AppleScript.
FIXTURES = Path.home() / "Library" / "Caches" / "macdmi" / "fixtures"
# iWork lists recently used fonts at the top of the font menus; a run (or a checker verification) that
# applies a font would put it there for every later run. Cleared at each reset while the app is quit.
RECENT_FONTS_KEY = "TSWPFontRecentFontNames"


def build_fixture(bundle: str, body: str, path: Path) -> None:
    """Create a document with the AppleScript `body` (run inside `tell d`, the new document), save
    it at `path` and leave it open. (With no document open, iWork apps show the Open panel, which
    runs in a separate process and takes the front.)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        subprocess.run(["rm", "-rf", str(path)], check=True)  # iWork documents are packages (directories)
    apple.run(fixture_script(bundle, body, path))


def fixture_script(bundle: str, body: str, path: Path) -> str:
    name = APP_NAMES[bundle]
    # the theme by id: its name is localized ("Blanc" in French), which broke the language condition
    new = ('make new document with properties {document theme:theme id "Application/White/Standard"}'
           if name == "Keynote" else "make new document")
    return f'''tell application "{name}"
  set d to {new}
  tell d
{body}
  end tell
  save d in POSIX file {apple.quote(str(path))}
end tell'''


def start_scripting(bundle: str, timeout: float = 60.0) -> None:
    """Start the app without UI (AppleScript `launch`) and wait until it answers scripting.
    Launching through the UI would show the Open panel, which runs in a separate system process
    and steals the front; a just-launched app also rejects `make new document` (-2710) at first."""
    name = APP_NAMES[bundle]
    apple.run(f'tell application "{name}" to launch')
    deadline = time.time() + timeout
    while True:
        try:
            apple.run(f'tell application "{name}" to count documents', timeout=10)
            return
        except (apple.AppleScriptError, subprocess.TimeoutExpired) as e:
            if time.time() > deadline:
                raise TimeoutError(f"{name} does not answer AppleScript: {e}") from e
            time.sleep(0.5)


def close_all(bundle: str) -> None:
    apple.run(f'tell application "{APP_NAMES[bundle]}" to close every document saving no', timeout=30)


def clear_recent_fonts(bundle: str) -> None:
    """Delete the app's recent-fonts list (in its sandbox container; needs Full Disk Access). A missing
    key or preferences domain is fine (there is no list); any other failure is raised, since a stale list would
    hand later runs their target font."""
    r = subprocess.run(["defaults", "delete", bundle, RECENT_FONTS_KEY], capture_output=True, text=True)
    if r.returncode and not any(s in r.stderr for s in ("does not exist", "Could not find", "not found")):
        raise RuntimeError(f"clearing {bundle} recent fonts failed: {r.stderr.strip()}")


def fresh(app: App, fixture_body: str | None, path: Path | None, steps: list[dict] | None = None,
          launch_args: list[str] | None = None, diag_dir: Path | None = None) -> None:
    """`_fresh`, retried once after a failure. The failed attempt's screen and window list are
    saved to `diag_dir` (when given) so the cause can be diagnosed afterwards."""
    try:
        _fresh(app, fixture_body, path, steps, launch_args)
    except (RuntimeError, LookupError, subprocess.TimeoutExpired) as e:
        if diag_dir is not None:
            diagnose(diag_dir, f"{type(e).__name__}: {e}")
        _fresh(app, fixture_body, path, steps, launch_args)


def diagnose(out: Path, reason: str) -> Path:
    """Full-screen PNG plus the on-screen window list (owner, title, layer) at the moment of a failure."""
    import json
    import Quartz
    out.mkdir(parents=True, exist_ok=True)
    stem = out / time.strftime("%H%M%S")
    subprocess.run(["screencapture", "-x", f"{stem}.png"], capture_output=True)
    wins = [{"owner": w.get("kCGWindowOwnerName"), "title": w.get("kCGWindowName"), "layer": w["kCGWindowLayer"]}
            for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID)]
    Path(f"{stem}.json").write_text(json.dumps({"reason": reason, "windows": wins}, indent=1))
    return stem


def _fresh(app: App, fixture_body: str | None, path: Path | None, steps: list[dict] | None,
           launch_args: list[str] | None) -> None:
    """Quit the app, rebuild the fixture, open it alone, dismiss stray windows, apply steps.
    `launch_args` (e.g. ["-AppleLanguages", "(fr)"]) start the app with those arguments. An app without
    documents (fixture_body None, e.g. Calculator) is just relaunched with its window."""
    app.quit(force=True)
    if app.bundle_id in APP_NAMES:
        clear_recent_fonts(app.bundle_id)
    if launch_args:
        subprocess.run(["open", "-b", app.bundle_id, "--args", *launch_args], check=True)
    if fixture_body is None:
        app.launch()
        for s in steps or []:
            apply_step(app, s)
        return
    start_scripting(app.bundle_id)
    close_all(app.bundle_id)  # windows restored from an earlier session
    build_fixture(app.bundle_id, fixture_body, path)
    app.launch(str(path), reopen=False)  # build_fixture left it open; opening it again re-reads the file
    dismiss_strays(app, {path.stem, path.name})
    if app.bundle_id == "com.apple.Pages":
        require_page_view()
    for s in steps or []:
        apply_step(app, s)


def require_page_view() -> None:
    """Pages must open documents in page view: in Screen View (the preference
    TPOpenNewBasicDocumentsInScreenView, switched off 2026-12-03) a document has no pages, and Page Break,
    Add Page and Document > Facing Pages are disabled. AppleScript then reports 0 pages."""
    n = int(apple.run('tell application "Pages" to count pages of front document'))
    if n < 1:
        raise RuntimeError("Pages opened the document in Screen View (0 pages); set "
                           "TPOpenNewBasicDocumentsInScreenView to false in Pages' container preferences")


def dismiss_strays(app: App, keep_titles: set[str], timeout: float = 10.0) -> None:
    """Close windows that are not the fixture document (e.g. Keynote's theme chooser on launch).
    An untitled window may still be loading, so it is only dismissed when it has a Cancel or close
    button; it is an error if it is still there at the deadline."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        strays = [w for w in app.windows() if (w.attr("AXTitle") or "") not in keep_titles]
        if not strays:
            return
        for w in strays:
            target = next((b for b in (w.attr("AXCancelButton"), w.attr("AXCloseButton")) if b is not None), None)
            if target is not None:
                type(w)(target).perform("AXPress")
        time.sleep(0.8)
    raise RuntimeError(f"stray windows remain: {[w.attr('AXTitle') for w in app.windows()]}")


def find(app: App, name: str, role: str | None = None, closed_menus: bool = False):
    for c in snapshot(app.element(), closed_menus=closed_menus):
        if c.name == name and (role is None or c.role == role):
            return c
    return None


def body_text_area(app: App):
    """The document body: the text area with the most text. (Pages' body text area has no stable
    name: AXTitle/AXDescription "Body" is sometimes reported and sometimes empty.)"""
    areas = [c for c in snapshot(app.element()) if c.role == "AXTextArea" and c.focused_window]
    return max(areas, key=lambda c: len(str(c.value or "")), default=None)


def find_layout_item(app: App, description: str):
    """Canvas object (AXLayoutItem) whose AXDescription starts with `description`."""
    def walk(el, depth):
        if el.attr("AXRole", {}) == "AXLayoutItem" and str(el.attr("AXDescription", {}) or "").startswith(description):
            return el
        if depth < 12:
            for c in el.children({}):
                hit = walk(c, depth + 1)
                if hit is not None:
                    return hit
        return None
    w = app.focused_window()
    return walk(w, 0) if w is not None else None


def apply_step(app: App, step: dict) -> None:
    """Setup vocabulary: {"keys": "cmd+a"}, {"type": "text"}, {"press": "Name", "role": "AXButton", "menu": false},
    {"select": "Rectangle"} (canvas object by description), {"select_paragraphs": "body", "start": 1, "end": 1}
    ("body" = the document body text area), {"wait": 1.0}, {"applescript": "..."}."""
    if "resize" in step:  # [width, height] of the focused window, in points
        from ApplicationServices import AXValueCreate, kAXValueCGSizeType
        w = app.focused_window()
        if w is None:
            raise LookupError("setup: no focused window to resize")
        w.set_attr("AXSize", AXValueCreate(kAXValueCGSizeType, tuple(step["resize"])))
    elif "select" in step:
        el = find_layout_item(app, step["select"])
        if el is None:
            raise LookupError(f"setup: canvas object {step['select']!r} not found")
        el.set_attr("AXSelected", True)
    elif "select_paragraphs" in step:
        from .runtime.interfaces import select_paragraphs
        c = body_text_area(app) if step["select_paragraphs"] == "body" else find(app, step["select_paragraphs"], "AXTextArea")
        if c is None:
            raise LookupError(f"setup: text area {step['select_paragraphs']!r} not found")
        r = select_paragraphs(c.el, step["start"], step.get("end"))
        if not r["ok"]:
            raise RuntimeError(f"setup: {r['error']}")
    elif "keys" in step:
        inp.press_keys(app.pid, step["keys"])
    elif "type" in step:
        inp.type_text(app.pid, step["type"])
    elif "press" in step:  # menu: true finds a menu-bar menu item without opening its menu
        c = find(app, step["press"], step.get("role"), closed_menus=step.get("menu", False))
        if c is None:
            raise LookupError(f"setup: control {step['press']!r} not found")
        c.el.perform("AXPress")
    elif "applescript" in step:
        apple.run(step["applescript"])
    elif "wait" not in step:
        raise ValueError(f"unknown setup step {step}")
    time.sleep(step.get("wait", 0.5))
