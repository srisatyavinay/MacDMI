"""Extract upstream DMI's Windows Office topologies from the Repomix dump.

They are used only as test fixtures for the app-independent code (tests marked
``upstream``) and stay in the gitignored docs/reference/ folder.
Usage: python scripts/extract_upstream_topologies.py
"""
import json
import re
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "docs" / "reference"
DUMP = REFERENCE / "repomix-output-dmi-interface-DMI.md"
OUT = REFERENCE / "upstream_topologies"
FILE = re.compile(
    r"^## File: ufo/automator/ui_control/dmi_nav_topology/(final_ui_navigation_graph_\w+_processed(?:_id_map)?\.json)\n"
    r"(`{3,})json\n(.*?)\n\2\n",
    re.S | re.M,
)


def main():
    OUT.mkdir(exist_ok=True)
    found = 0
    for m in FILE.finditer(DUMP.read_text(encoding="utf-8")):
        json.loads(m.group(3))  # fail loudly on a broken extraction
        (OUT / m.group(1)).write_text(m.group(3), encoding="utf-8")
        found += 1
    if found != 6:
        raise SystemExit(f"expected 6 topology files, found {found}")
    print(f"wrote {found} files to {OUT}")


if __name__ == "__main__":
    main()
