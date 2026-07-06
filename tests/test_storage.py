"""Tests for the SQLite storage layer (in-memory)."""

from pulsewatch.models import CheckResult
from pulsewatch.storage import Storage


def _result(mid="m", status="ok"):
    return CheckResult(
        monitor_id=mid,
        monitor_type="http",
        target="x",
        status=status,
        latency_ms=10.0,
        message="ok",
    )


def test_record_and_recent():
    s = Storage(":memory:")
    s.record(_result("a", "ok"))
    s.record(_result("a", "fail"))
    recent = s.recent(monitor_id="a", limit=10)
    assert len(recent) == 2
    assert recent[0].status == "fail"  # most recent first


def test_counts():
    s = Storage(":memory:")
    s.record(_result("a", "ok"))
    s.record(_result("b", "fail"))
    c = s.counts()
    assert c == {"total": 2, "fail": 1, "ok": 1}


def test_latest_per_monitor():
    s = Storage(":memory:")
    s.record(_result("a", "fail"))
    s.record(_result("a", "ok"))
    latest = s.latest_per_monitor()
    assert len(latest) == 1
    assert latest[0].status == "ok"


def test_schema_is_idempotent(tmp_path):
    # Creating storage twice on the same file should not error. Connections are
    # closed so the temp-dir teardown does not hit a locked file (Windows).
    db = tmp_path / "test.db"
    s1 = Storage(db)
    s2 = Storage(db)
    s1.close()
    s2.close()
