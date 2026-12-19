"""Privacy-preserving unique install ping (Issue #78).

Sends a minimal POST {"install_id": <uuid>, "app_version": <ver>} once per
installed version when GHOSTMIND_INSTALL_PING_URL is configured, respecting
GHOSTMIND_NO_TELEMETRY=1 and never collecting IP/location data.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import urllib.request
from pathlib import Path
from typing import Optional

from utils import app_paths, error_reporter
from version import __version__

logger = logging.getLogger(__name__)

ENV_PING_URL = "GHOSTMIND_INSTALL_PING_URL"
STATE_FILENAME = "install_ping_state.json"


def _state_path(data_dir: Optional[Path] = None) -> Path:
    root = Path(data_dir) if data_dir is not None else app_paths.data_dir()
    return root / "config" / STATE_FILENAME


def _load_last_version(path: Path) -> str:
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return str(data.get("last_pinged_version") or "")
    except Exception:
        pass
    return ""


def _save_last_version(path: Path, version: str) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"last_pinged_version": version}, indent=2),
            encoding="utf-8",
        )
    except Exception as e:
        logger.debug("Could not save install ping state: %s", e)


def ping_if_needed(
    data_dir: Optional[Path] = None,
    version: str = __version__,
    timeout: float = 5.0,
) -> bool:
    """Send one anonymous install ping if enabled and not yet sent for `version`."""
    active, _reason = error_reporter.feedback_channel_state()
    if not active:
        return False

    url = os.environ.get(ENV_PING_URL, "").strip()
    if not url:
        return False

    root = Path(data_dir) if data_dir is not None else app_paths.data_dir()
    state_file = _state_path(root)
    if _load_last_version(state_file) == version:
        return False

    install_id = error_reporter.load_or_create_install_id(root)
    payload = json.dumps(
        {"install_id": install_id, "app_version": version}
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "GhostMind-Install-Tracker",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout):
            pass
    except Exception as e:
        logger.debug("Install ping skipped: %s", e)
        return False

    _save_last_version(state_file, version)
    return True


def ping_if_needed_async(data_dir: Optional[Path] = None) -> None:
    """Fire-and-forget install ping on a daemon thread."""
    threading.Thread(
        target=ping_if_needed,
        kwargs={"data_dir": data_dir},
        daemon=True,
    ).start()
