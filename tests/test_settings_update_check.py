"""Tests for Settings -> About 'Check Update' and 'Update Now' (Issue #62)."""
from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QApplication

from ui.settings_panel import SettingsPanel
from utils.updater import UpdateCheck
from version import __version__


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _panel() -> SettingsPanel:
    return SettingsPanel({"provider": "groq", "model": "llama-3.1-8b-instant"})


class TestSettingsUpdateCheck:
    def test_initial_state_hides_update_now(self, qapp):
        panel = _panel()
        assert panel._check_update_btn.text() == "Check Update"
        assert panel._update_now_btn.isVisible() is False
        assert panel._update_status_label.text() == ""

    def test_up_to_date_shows_message_and_keeps_update_now_hidden(self, qapp):
        panel = _panel()
        check = UpdateCheck(tag=__version__, update_available=False)
        panel._on_update_check_done(check, "")

        assert panel._check_update_btn.isEnabled() is True
        assert panel._update_now_btn.isVisible() is False
        assert f"v{__version__}" in panel._update_status_label.text()
        assert "up to date" in panel._update_status_label.text().lower()

    def test_update_available_shows_update_now_button(self, qapp):
        panel = _panel()
        check = UpdateCheck(tag="9.9.9", update_available=True)
        panel._on_update_check_done(check, "")

        assert panel._check_update_btn.isEnabled() is True
        assert panel._update_now_btn.isHidden() is False
        assert "9.9.9" in panel._update_status_label.text()

    def test_network_error_shows_friendly_message(self, qapp):
        panel = _panel()
        panel._on_update_check_done(
            None,
            "Could not check for updates. Check your connection and try again.",
        )

        assert panel._check_update_btn.isEnabled() is True
        assert panel._update_now_btn.isVisible() is False
        assert "Could not check for updates" in panel._update_status_label.text()
