"""Load simulated Service Desk open incidents and expose as pandas DataFrame."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

_INCIDENTS_FILE = "incidents/service_desk_open.json"
_PRIORITY_ORDER = {"P1": 0, "P2": 1, "P3": 2, "P4": 3}


def _incidents_root() -> Path:
    env_root = os.environ.get("TOPOLOGY_ROOT")
    if env_root:
        return Path(env_root)
    here = Path(__file__).resolve().parent
    for candidate in (
        Path("/app/topology"),
        here / "topology",
        here.parent.parent / "topology",
    ):
        if (candidate / "incidents").is_dir():
            return candidate
    return here.parent.parent / "topology"


def load_incidents() -> dict[str, Any]:
    path = _incidents_root() / _INCIDENTS_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Incidents data not found: {path}")
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def format_duration(opened_at: str, now: datetime | None = None) -> str:
    """Human-readable time open, e.g. '2d 4h' or '45m'."""
    start = _parse_dt(opened_at)
    end = now or datetime.now(timezone.utc)
    delta = end - start
    total_minutes = int(delta.total_seconds() // 60)
    if total_minutes < 60:
        return f"{total_minutes}m"
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours < 24:
        return f"{hours}h {minutes}m" if minutes else f"{hours}h"
    days = hours // 24
    rem_hours = hours % 24
    return f"{days}d {rem_hours}h" if rem_hours else f"{days}d"


def format_last_update(value: str) -> str:
    dt = _parse_dt(value)
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def open_incidents_dataframe(data: dict[str, Any] | None = None) -> pd.DataFrame:
    data = data or load_incidents()
    now = datetime.now(timezone.utc)
    rows = []
    for inc in data.get("incidents", []):
        if inc.get("state", "Open") != "Open":
            continue
        assignee = inc.get("assignee")
        rows.append({
            "id": inc["id"],
            "summary": inc["summary"],
            "priority": inc["priority"],
            "assigned_group": inc["assigned_group"],
            "assignee": assignee if assignee else "—",
            "time_open": format_duration(inc["opened_at"], now),
            "last_status": inc["last_status"],
            "last_update": format_last_update(inc["last_update"]),
            "_opened_at": inc["opened_at"],
            "_last_update": inc["last_update"],
            "_has_assignee": bool(assignee),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["_priority_rank"] = df["priority"].map(lambda p: _PRIORITY_ORDER.get(p, 99))
    df = df.sort_values(["_priority_rank", "_last_update"], ascending=[True, False])
    return df.drop(columns=["_priority_rank", "_opened_at", "_last_update"])
