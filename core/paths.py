from __future__ import annotations

import os
from pathlib import Path

APP_DATA_FOLDER_NAME = "RoboVAI"


def get_app_data_dir() -> Path:
    """Return writable per-user app data directory and ensure it exists."""
    appdata_root = os.getenv("APPDATA")
    if appdata_root:
        base_dir = Path(appdata_root)
    else:
        base_dir = Path.home() / ".robovai"

    target_dir = base_dir / APP_DATA_FOLDER_NAME
    target_dir.mkdir(parents=True, exist_ok=True)
    return target_dir


def get_runtime_file(filename: str) -> Path:
    """Return a writable runtime file path under the app data directory."""
    if not filename or filename.strip() == "":
        raise ValueError("filename must not be empty")
    return get_app_data_dir() / filename
