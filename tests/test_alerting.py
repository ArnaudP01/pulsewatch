"""Tests for the alerting manager and webhook notifier."""

from pulsewatch.alerting import AlertManager, WebhookNotifier
from pulsewatch.models import CheckResult


def _ok(mid="m"):
    return CheckResult(
        monitor_id=mid, monitor_type="http", target="x", status="ok", latency_ms=1.0, message="ok"
    )


def _fail(mid="m"):
    return CheckResult(
        monitor_id=mid,
        monitor_type="http",
        target="x",
        status="fail",
        latency_ms=1.0,
        message="nope",
    )


class FakeNotifier:
    def __init__(self):
        self.calls = []

    def notify(self, result, event):
        self.calls.append((result.monitor_id, event))


def test_failure_then_recovery():
    n = FakeNotifier()
    am = AlertManager([n])
    assert am.evaluate(_ok()) == []  # ok first: no event
    assert am.evaluate(_fail()) == ["failure"]  # transition to failure
    assert am.evaluate(_fail()) == []  # still failing: no spam
    assert am.evaluate(_ok()) == ["recovery"]  # recovery


def test_dedup_no_spam():
    n = FakeNotifier()
    am = AlertManager([n])
    am.evaluate(_fail())
    am.evaluate(_fail())
    am.evaluate(_fail())
    assert n.calls == [("m", "failure")]


def test_seed_prevents_realert():
    n = FakeNotifier()
    am = AlertManager([n])
    am.seed([_fail()])  # already failing at startup
    assert am.evaluate(_fail()) == []  # no duplicate failure alert


def test_multiple_monitors_are_independent():
    n = FakeNotifier()
    am = AlertManager([n])
    am.evaluate(_fail("a"))
    am.evaluate(_fail("b"))
    assert {c[0] for c in n.calls} == {"a", "b"}


def test_webhook_notifies(monkeypatch):
    calls = []

    class Resp:
        def raise_for_status(self):
            pass

    def fake_post(url, json=None, timeout=10):
        calls.append((url, json))
        return Resp()

    monkeypatch.setattr("pulsewatch.alerting.requests.post", fake_post)
    notifier = WebhookNotifier("https://hook.example/x")
    notifier.notify(_fail(), "failure")
    notifier.notify(_ok(), "recovery")
    assert len(calls) == 2
    assert "FAILURE" in calls[0][1]["text"]
    assert "RECOVERY" in calls[1][1]["text"]
