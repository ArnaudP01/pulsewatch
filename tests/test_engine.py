"""Engine integration test: run_once records results and drives alerting (no network)."""

from pulsewatch.alerting import AlertManager
from pulsewatch.config import parse_config
from pulsewatch.engine import run_once
from pulsewatch.storage import Storage


class _FakeResponse:
    status_code = 200


def test_run_once_records_and_returns(monkeypatch):
    monkeypatch.setattr("pulsewatch.checks.requests.get", lambda *a, **k: _FakeResponse())
    cfg = parse_config(
        {
            "settings": {"storage": ":memory:"},
            "monitors": [{"id": "w", "type": "http", "target": "https://x"}],
        }
    )
    storage = Storage(":memory:")
    results = run_once(cfg, storage, AlertManager([]))
    assert len(results) == 1
    assert results[0].ok
    assert storage.counts()["total"] == 1
