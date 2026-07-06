"""SQLite-backed history of check results."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import CheckResult

_SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    monitor_id TEXT NOT NULL,
    monitor_type TEXT NOT NULL,
    target TEXT,
    status TEXT NOT NULL,
    latency_ms REAL,
    message TEXT,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_results_monitor_ts
    ON results(monitor_id, timestamp DESC);
"""


class Storage:
    """A thin, persistent wrapper around a SQLite database.

    Use the special path ``":memory:"`` for an ephemeral, in-process database
    (handy in tests).
    """

    def __init__(self, path: str | Path = "pulsewatch.db") -> None:
        self.path = str(path)
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def record(self, result: CheckResult) -> None:
        self._conn.execute(
            """INSERT INTO results
               (monitor_id, monitor_type, target, status, latency_ms, message, timestamp)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                result.monitor_id,
                result.monitor_type,
                result.target,
                result.status,
                result.latency_ms,
                result.message,
                result.timestamp,
            ),
        )
        self._conn.commit()

    def latest_per_monitor(self) -> list[CheckResult]:
        rows = self._conn.execute(
            """SELECT * FROM (
                   SELECT *, ROW_NUMBER() OVER (
                       PARTITION BY monitor_id ORDER BY timestamp DESC, id DESC
                   ) AS rn FROM results
               ) WHERE rn = 1"""
        ).fetchall()
        return [_row_to_result(r) for r in rows]

    def recent(self, monitor_id: str | None = None, limit: int = 100) -> list[CheckResult]:
        if monitor_id:
            query = (
                "SELECT * FROM results WHERE monitor_id = ? "
                "ORDER BY timestamp DESC, id DESC LIMIT ?"
            )
            rows = self._conn.execute(query, (monitor_id, limit)).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM results ORDER BY timestamp DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_row_to_result(r) for r in rows]

    def counts(self) -> dict[str, int]:
        total = self._conn.execute("SELECT COUNT(*) AS c FROM results").fetchone()["c"]
        fails = self._conn.execute(
            "SELECT COUNT(*) AS c FROM results WHERE status = 'fail'"
        ).fetchone()["c"]
        return {"total": total, "fail": fails, "ok": total - fails}


def _row_to_result(row: sqlite3.Row) -> CheckResult:
    return CheckResult(
        monitor_id=row["monitor_id"],
        monitor_type=row["monitor_type"],
        target=row["target"],
        status=row["status"],
        latency_ms=row["latency_ms"],
        message=row["message"],
        timestamp=row["timestamp"],
    )
