"""Tests for the check handlers (network/psutil fully mocked)."""

import requests

from pulsewatch.checks import run_check
from pulsewatch.models import Monitor


class _FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


def _raise_oserror(*_args, **_kwargs):
    raise OSError("boom")


def test_http_ok(monkeypatch):
    monkeypatch.setattr(
        "pulsewatch.checks.requests.get", lambda *a, **k: _FakeResponse(200)
    )
    m = Monitor(id="w", type="http", target="https://x", options={"expect_status": 200})
    r = run_check(m)
    assert r.ok
    assert r.latency_ms is not None


def test_http_wrong_status(monkeypatch):
    monkeypatch.setattr(
        "pulsewatch.checks.requests.get", lambda *a, **k: _FakeResponse(500)
    )
    m = Monitor(id="w", type="http", target="https://x", options={"expect_status": 200})
    r = run_check(m)
    assert not r.ok
    assert "500" in r.message


def test_http_request_error(monkeypatch):
    def boom(*_a, **_k):
        raise requests.ConnectionError("boom")

    monkeypatch.setattr("pulsewatch.checks.requests.get", boom)
    m = Monitor(id="w", type="http", target="https://x")
    r = run_check(m)
    assert not r.ok
    assert "request error" in r.message


def test_tcp_ok(monkeypatch):
    class FakeSock:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

    monkeypatch.setattr(
        "pulsewatch.checks.socket.create_connection", lambda *a, **k: FakeSock()
    )
    m = Monitor(id="t", type="tcp", target="example.com:80")
    assert run_check(m).ok


def test_tcp_fail(monkeypatch):
    monkeypatch.setattr("pulsewatch.checks.socket.create_connection", _raise_oserror)
    m = Monitor(id="t", type="tcp", target="example.com:80")
    r = run_check(m)
    assert not r.ok
    assert "connection failed" in r.message


def test_tcp_bad_target():
    m = Monitor(id="t", type="tcp", target="no-port-here")
    assert not run_check(m).ok


def test_disk_over_threshold(monkeypatch):
    class Usage:
        percent = 95.0

    monkeypatch.setattr("pulsewatch.checks.psutil.disk_usage", lambda p: Usage())
    m = Monitor(id="d", type="disk", target="/", options={"max_percent": 85})
    r = run_check(m)
    assert not r.ok
    assert "disk" in r.message


def test_disk_under_threshold(monkeypatch):
    class Usage:
        percent = 40.0

    monkeypatch.setattr("pulsewatch.checks.psutil.disk_usage", lambda p: Usage())
    m = Monitor(id="d", type="disk", target="/", options={"max_percent": 85})
    assert run_check(m).ok


def test_cpu_over_threshold(monkeypatch):
    monkeypatch.setattr("pulsewatch.checks.psutil.cpu_percent", lambda interval=0: 95.0)
    m = Monitor(id="c", type="cpu", options={"max_percent": 90})
    assert not run_check(m).ok


def test_memory_ok(monkeypatch):
    class Mem:
        percent = 50.0

    monkeypatch.setattr("pulsewatch.checks.psutil.virtual_memory", lambda: Mem())
    m = Monitor(id="m", type="memory", options={"max_percent": 90})
    assert run_check(m).ok
