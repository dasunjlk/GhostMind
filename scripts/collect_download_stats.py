"""Snapshot GitHub Release asset download counts and compute daily/weekly/monthly deltas."""
from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def fetch_releases(repo: str = "dasunjlk/GhostMind", token: Optional[str] = None) -> List[Dict[str, Any]]:
    url = f"https://api.github.com/repos/{repo}/releases?per_page=100"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "GhostMind-Download-Stats",
    }
    tok = token or os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def record_snapshot(
    history: List[Dict[str, Any]],
    releases: List[Dict[str, Any]],
    today: Optional[str] = None,
) -> List[Dict[str, Any]]:
    day = today or dt.date.today().isoformat()
    by_key: Dict[Tuple[str, str, str], Dict[str, Any]] = {
        (str(r["date"]), str(r["tag"]), str(r["asset"])): dict(r)
        for r in history
    }
    for rel in releases:
        tag = str(rel.get("tag_name") or "").strip()
        if not tag:
            continue
        for asset in rel.get("assets") or []:
            name = str(asset.get("name") or "").strip()
            if not name:
                continue
            by_key[(day, tag, name)] = {
                "date": day,
                "tag": tag,
                "asset": name,
                "downloads": int(asset.get("download_count") or 0),
            }
    return sorted(by_key.values(), key=lambda r: (r["date"], r["tag"], r["asset"]))


def compute_deltas(
    history: List[Dict[str, Any]],
    today: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return per-(tag, asset) totals plus 1d, 7d, and 30d download deltas."""
    ref = dt.date.fromisoformat(today) if today else dt.date.today()
    d1 = (ref - dt.timedelta(days=1)).isoformat()
    d7 = (ref - dt.timedelta(days=7)).isoformat()
    d30 = (ref - dt.timedelta(days=30)).isoformat()

    series: Dict[Tuple[str, str], Dict[str, int]] = {}
    for row in history:
        key = (str(row["tag"]), str(row["asset"]))
        series.setdefault(key, {})[str(row["date"])] = int(row["downloads"])

    def _at_or_before(dates: Dict[str, int], target: str) -> int:
        eligible = [d for d in dates if d <= target]
        return dates[max(eligible)] if eligible else 0

    out: List[Dict[str, Any]] = []
    for (tag, asset), dates in sorted(series.items()):
        latest_date = max(dates)
        total = dates[latest_date]
        out.append(
            {
                "tag": tag,
                "asset": asset,
                "total": total,
                "daily": max(0, total - _at_or_before(dates, d1)),
                "weekly": max(0, total - _at_or_before(dates, d7)),
                "monthly": max(0, total - _at_or_before(dates, d30)),
            }
        )
    return out


def render_summary(deltas: List[Dict[str, Any]], today: str) -> str:
    lines = [
        f"# GhostMind Download Stats ({today})",
        "",
        "| Version | Asset | Total | Daily (1d) | Weekly (7d) | Monthly (30d) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for row in deltas:
        lines.append(
            f"| {row['tag']} | {row['asset']} | {row['total']} | "
            f"+{row['daily']} | +{row['weekly']} | +{row['monthly']} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    out_dir = Path(os.environ.get("STATS_DIR", "stats"))
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "downloads.json"
    summary_path = out_dir / "SUMMARY.md"

    history: List[Dict[str, Any]] = []
    if json_path.is_file():
        history = json.loads(json_path.read_text(encoding="utf-8"))

    today = dt.date.today().isoformat()
    releases = fetch_releases()
    updated = record_snapshot(history, releases, today=today)
    deltas = compute_deltas(updated, today=today)

    json_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    summary_path.write_text(render_summary(deltas, today), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
