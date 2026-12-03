"""Verify every task's success check: it must FAIL on the untouched fixture and PASS after the task is
solved directly through AppleScript (no agent). Run before any sweep.

    python scripts/verify_checkers.py [task_id ...]
"""
import sys
import time

from macdmi import apple, env
from macdmi.ax import input as inp
from macdmi.eval.checks import APP_NAMES, run_checks
from macdmi.eval.tasks import load_tasks, prepare

def _range(rng: str, *props) -> str:
    """AppleScript setting range-level properties of table 1 (multi-surface Numbers tasks)."""
    return "tell table 1 of sheet 1\n" + "".join(f'set {k} of range "{rng}" to {v}\n' for k, v in props) + "end tell"


SOLUTIONS = {
    "pages_bold_title": 'set font of paragraph 1 of body text to "HelveticaNeue-Bold"',
    "pages_font_courier": 'set font of every paragraph of body text to "CourierNewPSMT"',
    "pages_font_wingdings": 'set font of every paragraph of body text to "Wingdings-Regular"',
    "pages_font_wingdings2": 'set font of every paragraph of body text to "Wingdings2"',
    "pages_font_wingdings3": 'set font of every paragraph of body text to "Wingdings3"',
    "pages_size_24": "set size of paragraph 2 of body text to 24",
    "pages_title_style": 'set size of paragraph 1 of body text to 20\nset font of paragraph 1 of body text to "HelveticaNeue-Bold"\n'
                         "set color of paragraph 1 of body text to {65535, 0, 0}",
    "numbers_bold_cell": 'set font name of cell "C2" of table 1 of sheet 1 to "HelveticaNeue-Bold"',
    "numbers_currency": 'set format of cell "B2" of table 1 of sheet 1 to currency\nset format of cell "B3" of table 1 of sheet 1 to currency',
    "numbers_sort": "tell table 1 of sheet 1 to sort by column 2 direction descending",
    "numbers_total": 'tell table 1 of sheet 1\nadd row below last row\nset value of cell 1 of last row to "Total"\n'
                     'set value of cell 2 of last row to "=SUM(B2:B3)"\nend tell',
    "keynote_new_slide": "make new slide",
    "keynote_dissolve": "set transition properties of slide 1 to {transition effect:dissolve}",
    "keynote_widescreen": "set width to 1920\nset height to 1080",
    "keynote_title_style": "set size of object text of default title item of slide 2 to 60\n"
                           'set font of object text of default title item of slide 2 to "HelveticaNeue-MediumItalic"',
    "pages_font_times": 'set font of every paragraph of body text to "TimesNewRomanPSMT"',
    "pages_blank_page": "gui",  # see blank_page(): an AppleScript-typed page-break character makes no page
    "numbers_freeze_ab": "set header column count of table 1 of sheet 1 to 2",
    "numbers_sort_amount": "tell table 1 of sheet 1 to sort by column 3 direction ascending",
    "numbers_unique_names": 'tell table 1 of sheet 1\nrepeat with p in {{"B2", "Alice"}, {"B3", "Bob"}, {"B4", "Carol"}, '
                            '{"B5", "Dave"}}\nset value of cell (item 1 of p) to item 2 of p\nend repeat\nend tell',
    "numbers_popup": "tell table 1 of sheet 1\nrepeat with r from 2 to 5\nset format of cell 3 of row r to pop up menu\n"
                     "end repeat\nend tell",
    "keynote_duplicate_last2": "duplicate slide 3\nduplicate slide 4",  # a copy goes to the end
    "keynote_portrait": "set width to 1080\nset height to 1920",
    # multi-surface Numbers tasks: the range-level properties the agent sets through the inspector
    "numbers_ms_price": _range("D2:D6", ("format", "currency"), ("font name", '"HelveticaNeue-Bold"'), ("alignment", "right"),
                               ("font size", 14)),
    "numbers_ms_header": _range("A1:E1", ("font name", '"HelveticaNeue-Italic"'), ("font size", 18), ("alignment", "center"),
                                ("text wrap", "true")),
    "numbers_ms_layout": "tell table 1 of sheet 1\nset header row count to 2\nset header column count to 2\n"
                         "set footer row count to 1\nend tell",
    "numbers_ms_percent": _range("E2:E6", ("format", "percent"), ("font name", '"HelveticaNeue-Italic"'), ("alignment", "center"),
                                 ("font size", 16)),
    "numbers_ms_units": _range("C2:C6", ("format", "number"), ("font name", '"HelveticaNeue-Bold"'), ("alignment", "left"),
                               ("text wrap", "true")),
    "numbers_ms_mixed": _range("B2:B6", ("font name", '"HelveticaNeue-Bold"'), ("font size", 14), ("text wrap", "true"))
                        .replace("end tell", "set footer row count to 1\nend tell"),
    # multi-surface Pages and Keynote tasks
    "pages_ms_title": 'set font of paragraph 1 of body text to "Georgia-Bold"\nset size of paragraph 1 of body text to 28\n'
                      "set facing pages to true",
    "pages_ms_body": 'set font of paragraphs 2 thru 3 of body text to "TimesNewRomanPS-ItalicMT"\n'
                     "set size of paragraphs 2 thru 3 of body text to 14",
    "pages_ms_note": 'set font of paragraph 4 of body text to "CourierNewPS-BoldMT"\nset size of paragraph 4 of body text to 16\n'
                     "set facing pages to true",
    "pages_ms_all": 'set font of every paragraph of body text to "AvenirNext-Medium"\nset size of every paragraph of body text to 13',
    "pages_ms_heading": 'set font of paragraph 1 of body text to "Futura-MediumItalic"\nset size of paragraph 1 of body text to 24',
    "pages_ms_mixed": 'set font of paragraph 2 of body text to "Baskerville-SemiBold"\nset size of paragraph 2 of body text to 18\n'
                      "set facing pages to true",
    "keynote_ms_geometry": "tell shape 1 of slide 1\nset width to 300\nset height to 200\nset rotation to 30\nend tell",
    "keynote_ms_style": "tell shape 1 of slide 1\nset reflection showing to true\nset opacity to 60\nset rotation to 45\nend tell",
    "keynote_ms_text": 'tell shape 1 of slide 1\nset font of object text to "HelveticaNeue-Bold"\nset size of object text to 36\n'
                       "set opacity to 70\nend tell",
    "keynote_ms_playback": "set auto play to true\nset auto loop to true\nset auto restart to true",
    "keynote_ms_textgeo": 'tell shape 1 of slide 1\nset font of object text to "HelveticaNeue-Italic"\nset size of object text to 40\n'
                          "set width to 400\nend tell",
    "keynote_ms_mixed": "tell shape 1 of slide 1\nset reflection showing to true\nset size of object text to 28\nend tell\n"
                        "set auto loop to true",
    # second-round replacements
    "numbers_ms_headcols": _range("A1:E1", ("font name", '"HelveticaNeue-BoldItalic"'), ("font size", 18), ("alignment", "center"))
                           .replace("end tell", "set header column count to 2\nend tell"),
    "keynote_ms_numbers": "set slide numbers showing to true\nset auto loop to true\nset opacity of shape 1 of slide 1 to 50",
    "keynote_ms_layout": "tell shape 1 of slide 1\nset rotation to 30\nset reflection showing to true\nset size of object text to 36\n"
                         "end tell\nset auto play to true",
    "keynote_ms_textstyle": 'tell shape 1 of slide 1\nset font of object text to "HelveticaNeue-BoldItalic"\n'
                            "set size of object text to 40\nset width to 400\nend tell",
    "keynote_ms_show": "set auto play to true\nset auto loop to true\nset auto restart to true\nset slide numbers showing to true",
    "keynote_ms_fade": "tell shape 1 of slide 1\nset opacity to 40\nset rotation to 15\nset height to 250\nend tell\n"
                       "set slide numbers showing to true",
    "keynote_ms_loop": 'tell shape 1 of slide 1\nset reflection showing to true\nset font of object text to "HelveticaNeue-Italic"\n'
                       "set size of object text to 28\nend tell\nset auto loop to true\nset auto restart to true",
}


def blank_page(app) -> None:
    """Insertion point at the end of the body, then Insert > Page Break (its menu opened first, so the
    item is validated and enabled)."""
    body = env.body_text_area(app)
    body.el.set_attr("AXFocused", True)
    inp.press_keys(app.pid, "cmd+down")
    time.sleep(0.4)
    env.find(app, "Insert", "AXMenuBarItem").el.perform("AXPress")
    time.sleep(0.8)
    env.find(app, "Page Break", "AXMenuItem").el.perform("AXPress")
    time.sleep(1.5)


def main(ids):
    apps, tasks = load_tasks()
    bad = 0
    for t in tasks:
        if ids and t["id"] not in ids:
            continue
        app = prepare(t, apps[t["app"]])
        before = run_checks(t["app"], t["check"])
        # multi-surface tasks: every sub-change must be needed, so each check must fail on the fixture on its own
        held = [d for d in before["details"] if d["ok"]] if t["tier"] == "multi-surface" else []
        if SOLUTIONS[t["id"]] == "gui":
            blank_page(app)
        else:
            apple.run(f'tell application "{APP_NAMES[t["app"]]}" to tell front document\n{SOLUTIONS[t["id"]]}\nend tell')
        after = run_checks(t["app"], t["check"])
        ok = not before["success"] and after["success"] and not held
        bad += not ok
        print(f"{'OK  ' if ok else 'BAD '} {t['id']:22s} fixture={before['success']} solved={after['success']}"
              + (f" already-true-on-fixture={[d['script'] for d in held]}" if held else ""))
        if not ok:
            for d in after["details"] + before["details"]:
                print("      ", d["script"], d["op"], d.get("expect"), "->", d["observed"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
