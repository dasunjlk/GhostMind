"""Tests for scripts/collect_download_stats.py (Issue #68)."""
from __future__ import annotations

from scripts.collect_download_stats import compute_deltas, record_snapshot, render_summary


def test_record_snapshot_deduplicates_same_day():
    releases = [
        {
            "tag_name": "v1.2.0",
            "assets": [{"name": "GhostMind-Setup-1.2.0.exe", "download_count": 42}],
        }
    ]
    h1 = record_snapshot([], releases, today="2026-12-19")
    releases[0]["assets"][0]["download_count"] = 50
    h2 = record_snapshot(h1, releases, today="2026-12-19")
    assert len(h2) == 1
    assert h2[0]["downloads"] == 50


def test_compute_deltas_daily_weekly_monthly():
    history = [
        {"date": "2026-11-19", "tag": "v1.1.0", "asset": "Setup.exe", "downloads": 100},
        {"date": "2026-12-12", "tag": "v1.1.0", "asset": "Setup.exe", "downloads": 150},
        {"date": "2026-12-18", "tag": "v1.1.0", "asset": "Setup.exe", "downloads": 170},
        {"date": "2026-12-19", "tag": "v1.1.0", "asset": "Setup.exe", "downloads": 180},
    ]
    deltas = compute_deltas(history, today="2026-12-19")
    assert len(deltas) == 1
    row = deltas[0]
    assert row["total"] == 180
    assert row["daily"] == 10
    assert row["weekly"] == 30
    assert row["monthly"] == 80

    md = render_summary(deltas, "2026-12-19")
    assert "| v1.1.0 | Setup.exe | 180 | +10 | +30 | +80 |" in md
