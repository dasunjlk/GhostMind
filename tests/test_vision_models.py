"""Tests for optional vision-model support (Issue #65)."""
from __future__ import annotations

import base64

import pytest
from PIL import Image
from PyQt6.QtWidgets import QApplication

import core.screen_reader as screen_reader
import main as app_main
from core.ai_engine import build_vision_user_message
from ui.settings_panel import SettingsPanel


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_vision_enabled_defaults_off():
    assert app_main.DEFAULT_SETTINGS["vision_enabled"] is False


def test_settings_panel_vision_toggle_persists(qapp):
    panel = SettingsPanel({"vision_enabled": False})
    assert panel.collect_data()["vision_enabled"] is False

    panel.apply_data({"vision_enabled": True})
    assert panel.collect_data()["vision_enabled"] is True


def test_capture_screen_png_b64_encodes_png(monkeypatch):
    monkeypatch.setattr(
        screen_reader,
        "capture_screen",
        lambda _mid: Image.new("RGB", (32, 32), color=(10, 20, 30)),
    )
    b64 = screen_reader.capture_screen_png_b64(1)
    raw = base64.b64decode(b64)
    assert raw.startswith(b"\x89PNG\r\n\x1a\n")


def test_build_vision_user_message_shape():
    parts = build_vision_user_message("ZmFrZQ==")
    assert len(parts) == 2
    assert parts[0]["type"] == "text"
    assert parts[1]["type"] == "image_url"
    assert parts[1]["image_url"]["url"] == "data:image/png;base64,ZmFrZQ=="
