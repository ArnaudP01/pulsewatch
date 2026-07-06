"""Alerting: emit events only on state transitions to avoid spam."""

from __future__ import annotations

import logging
from typing import Protocol

import requests

from .models import CheckResult

logger = logging.getLogger(__name__)


class Notifier(Protocol):
    def notify(self, result: CheckResult, event: str) -> None: ...


class WebhookNotifier:
    """Posts a Slack/Mattermost/Discord-compatible JSON payload to a URL."""

    def __init__(self, url: str, on_failure: bool = True, on_recovery: bool = True) -> None:
        self.url = url
        self.on_failure = on_failure
        self.on_recovery = on_recovery

    def notify(self, result: CheckResult, event: str) -> None:
        if event == "failure" and not self.on_failure:
            return
        if event == "recovery" and not self.on_recovery:
            return
        emoji = "🔴" if event == "failure" else "🟢"
        payload = {"text": f"{emoji} [{event.upper()}] {result.monitor_id}: {result.message}"}
        try:
            requests.post(self.url, json=payload, timeout=10).raise_for_status()
        except requests.RequestException as exc:
            logger.warning("webhook notify failed: %s", exc)


class AlertManager:
    """Tracks per-monitor state and fires on transitions (ok→fail, fail→ok).

    Calling ``seed()`` with the last known results (e.g. from storage on
    startup) prevents a re-alert storm after a restart.
    """

    def __init__(self, notifiers: list[Notifier]) -> None:
        self._notifiers = notifiers
        self._failing: set[str] = set()

    def seed(self, latest_results: list[CheckResult]) -> None:
        self._failing = {r.monitor_id for r in latest_results if not r.ok}

    def evaluate(self, result: CheckResult) -> list[str]:
        """Process a result; return the events that were emitted for it."""
        events: list[str] = []
        if not result.ok and result.monitor_id not in self._failing:
            self._failing.add(result.monitor_id)
            events.append("failure")
        elif result.ok and result.monitor_id in self._failing:
            self._failing.discard(result.monitor_id)
            events.append("recovery")
        for event in events:
            for notifier in self._notifiers:
                notifier.notify(result, event)
        return events
