"""Task loading and per-run environment setup."""
from __future__ import annotations

from pathlib import Path

import yaml

from .. import env
from ..ax.app import App

ROOT_DIR = Path(__file__).resolve().parents[3]
TASK_FILE = ROOT_DIR / "tasks" / "iwork.yaml"
BUNDLES = {"pages": "com.apple.Pages", "numbers": "com.apple.Numbers", "keynote": "com.apple.Keynote"}


def load_tasks(path: Path = TASK_FILE) -> tuple[dict, list[dict]]:
    data = yaml.safe_load(path.read_text())
    return data["apps"], data["tasks"]


def task_by_id(task_id: str, path: Path = TASK_FILE) -> tuple[dict, dict]:
    apps, tasks = load_tasks(path)
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        raise KeyError(f"unknown task {task_id!r}")
    return apps[task["app"]], task


def prepare(task: dict, app_cfg: dict, diag_dir: Path | None = None) -> App:
    """Fresh app with the task's fixture document open and the setup steps applied."""
    app = App(BUNDLES[task["app"]])
    path = env.FIXTURES / f"{task['id']}{env.DOC_EXT[app.bundle_id]}"
    env.fresh(app, app_cfg["fixture"], path, task.get("setup") or [], diag_dir=diag_dir)
    return app
