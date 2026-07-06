"""The monitoring engine: run checks, persist results, fire alerts."""

from __future__ import annotations

import logging
import time

from .alerting import AlertManager
from .checks import run_check
from .config import Config
from .models import CheckResult
from .storage import Storage

logger = logging.getLogger(__name__)


def run_once(config: Config, storage: Storage, alerter: AlertManager) -> list[CheckResult]:
    """Run every monitor a single time and return the results."""
    results: list[CheckResult] = []
    for monitor in config.monitors:
        result = run_check(monitor)
        storage.record(result)
        events = alerter.evaluate(result)
        _log_result(result, events)
        results.append(result)
    return results


def run_loop(
    config: Config, storage: Storage, alerter: AlertManager, once: bool = False
) -> None:
    """Run checks on each monitor's own interval, forever (until Ctrl-C)."""
    alerter.seed(storage.latest_per_monitor())
    if once or not config.monitors:
        run_once(config, storage, alerter)
        return

    next_run = {m.id: 0.0 for m in config.monitors}
    logger.info("starting monitor loop with %d monitor(s)", len(config.monitors))
    try:
        while True:
            now = time.monotonic()
            for monitor in config.monitors:
                if now >= next_run[monitor.id]:
                    result = run_check(monitor)
                    storage.record(result)
                    events = alerter.evaluate(result)
                    _log_result(result, events)
                    next_run[monitor.id] = now + monitor.interval
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("stopping monitor loop")


def _log_result(result: CheckResult, events: list[str]) -> None:
    level = logging.INFO if result.ok else logging.WARNING
    extra = f" events={events}" if events else ""
    logger.log(level, "[%s] %s: %s%s", result.monitor_id, result.status, result.message, extra)
