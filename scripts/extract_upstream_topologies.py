"""Copy upstream DMI's Windows Office topologies out of a clone of the upstream repo.

They are used only as test fixtures for the app-independent code (tests marked
``upstream``) and stay in the gitignored docs/reference/ folder.
Usage:
    git clone --depth 1 https://github.com/dmi-interface/DMI docs/reference/DMI
    python scripts/extract_upstream_topologies.py
"""
import json
import shutil
from pathlib import Path

REFERENCE = Path(__file__).resolve().parents[1] / "docs" / "reference"
SRC = REFERENCE / "DMI" / "ufo" / "automator" / "ui_control" / "dmi_nav_topology"
OUT = REFERENCE / "upstream_topologies"


def main():
    files = sorted(SRC.glob("final_ui_navigation_graph_*_processed*.json"))
    if len(files) != 6:
        raise SystemExit(f"expected 6 topology files in {SRC}, found {len(files)}")
    OUT.mkdir(exist_ok=True)
    for f in files:
        json.loads(f.read_text(encoding="utf-8"))  # fail loudly on a broken file
        shutil.copyfile(f, OUT / f.name)
    print(f"copied {len(files)} files to {OUT}")


if __name__ == "__main__":
    main()
