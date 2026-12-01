"""Verify every task's success check: it must FAIL on the untouched fixture and PASS after the task is
solved directly through AppleScript (no agent). Run before any sweep.

    python scripts/verify_checkers.py [task_id ...]
"""
import sys

from macdmi import apple
from macdmi.eval.checks import APP_NAMES, run_checks
from macdmi.eval.tasks import load_tasks, prepare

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
}


def main(ids):
    apps, tasks = load_tasks()
    bad = 0
    for t in tasks:
        if ids and t["id"] not in ids:
            continue
        prepare(t, apps[t["app"]])
        before = run_checks(t["app"], t["check"])
        apple.run(f'tell application "{APP_NAMES[t["app"]]}" to tell front document\n{SOLUTIONS[t["id"]]}\nend tell')
        after = run_checks(t["app"], t["check"])
        ok = not before["success"] and after["success"]
        bad += not ok
        print(f"{'OK  ' if ok else 'BAD '} {t['id']:22s} fixture={before['success']} solved={after['success']}")
        if not ok:
            for d in after["details"] + before["details"]:
                print("      ", d["script"], d["op"], d.get("expect"), "->", d["observed"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
