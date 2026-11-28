"""The cat lives in .gitcat/state.json inside the repository."""

from __future__ import annotations

import datetime as dt
import json
import os
from typing import Any, Dict, Optional

STATE_DIR = ".gitcat"
STATE_FILE = "state.json"
VERSION = 1

DEFAULT_NAME = "小喵"


def state_path(root: str) -> str:
    return os.path.join(root, STATE_DIR, STATE_FILE)


def new_state(name: str = DEFAULT_NAME) -> Dict[str, Any]:
    return {
        "version": VERSION,
        "name": name,
        "created_at": dt.datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "total_xp": 0,
        "commits": 0,
        "current_streak": 0,
        "best_streak": 0,
        "last_day": None,
        "insertions": 0,
        "deletions": 0,
        "achievements": [],
        "seen": [],
        "history": [],
    }


def load(root: str) -> Optional[Dict[str, Any]]:
    path = state_path(root)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    merged = new_state(data.get("name", DEFAULT_NAME))
    merged.update(data)
    return merged


def save(root: str, state: Dict[str, Any]) -> str:
    directory = os.path.join(root, STATE_DIR)
    os.makedirs(directory, exist_ok=True)
    path = state_path(root)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)
    return path
