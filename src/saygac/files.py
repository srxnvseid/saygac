"""The folder Saygac writes to, and small settings files."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def app_home() -> Path:
    """The usage log and settings. SAYGAC_HOME overrides it (used by the demo and the tests)."""
    override = os.environ.get("SAYGAC_HOME")
    if override:
        return Path(override)
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "Saygac"


def read_settings() -> dict[str, Any]:
    default = {"accepted": 0, "budget": 0, "warned": "", "check_updates": True, "auto_download": True, "skip": "", "ran": "", "prices": {}, "off": [], "plans": {}, "extras": {}}
    try:
        return default | json.loads((app_home() / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_settings(**changes: Any) -> dict[str, Any]:
    value = read_settings() | changes
    path = app_home() / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".tmp")
    part.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(part, path)
    return value
