"""Tests for utils/install_tracker.py (Issue #78)."""
from __future__ import annotations

import json
import urllib.request

import pytest

from utils import install_tracker


@pytest.fixture
def telemetry_on(monkeypatch):
    monkeypatch.setenv("GHOSTMIND_FORCE_TELEMETRY", "1")
    monkeypatch.delenv("GHOSTMIND_NO_TELEMETRY", raising=False)
    monkeypatch.setenv("GHOSTMIND_INSTALL_PING_URL", "https://example.com/ping")


def test_skips_when_telemetry_disabled(monkeypatch, tmp_path):
    monkeypatch.setenv("GHOSTMIND_NO_TELEMETRY", "1")
    monkeypatch.setenv("GHOSTMIND_INSTALL_PING_URL", "https://example.com/ping")
    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.2.0") is False


def test_skips_when_url_unset(monkeypatch, tmp_path):
    monkeypatch.setenv("GHOSTMIND_FORCE_TELEMETRY", "1")
    monkeypatch.delenv("GHOSTMIND_INSTALL_PING_URL", raising=False)
    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.2.0") is False


def test_pings_once_per_version_and_repings_on_upgrade(telemetry_on, monkeypatch, tmp_path):
    sent = []

    class _Resp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def _fake_urlopen(req, timeout=5.0):
        sent.append(json.loads(req.data.decode("utf-8")))
        return _Resp()

    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)

    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.2.0") is True
    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.2.0") is False
    assert len(sent) == 1
    assert sent[0]["app_version"] == "1.2.0"
    assert len(sent[0]["install_id"]) >= 8

    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.3.0") is True
    assert len(sent) == 2
    assert sent[1]["app_version"] == "1.3.0"


def test_network_error_never_raises(telemetry_on, monkeypatch, tmp_path):
    def _boom(_req, timeout=5.0):
        raise ConnectionError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    assert install_tracker.ping_if_needed(data_dir=tmp_path, version="1.2.0") is False
