"""Check implementations — each turns a Monitor into a CheckResult."""

from __future__ import annotations

import socket
import time

import psutil
import requests

from .models import CheckResult, Monitor


def run_check(monitor: Monitor) -> CheckResult:
    """Dispatch a monitor to its check handler."""
    handlers = {
        "http": _check_http,
        "tcp": _check_tcp,
        "disk": _check_disk,
        "cpu": _check_cpu,
        "memory": _check_memory,
    }
    handler = handlers.get(monitor.type)
    if handler is None:
        return _result(monitor, "fail", f"unsupported monitor type: {monitor.type}", None)
    return handler(monitor)


def _check_http(monitor: Monitor) -> CheckResult:
    url = monitor.target
    expect = monitor.options.get("expect_status")
    start = time.monotonic()
    try:
        resp = requests.get(url, timeout=monitor.timeout)
    except requests.RequestException as exc:
        return _result(monitor, "fail", f"request error: {exc}", _elapsed_ms(start))
    latency = _elapsed_ms(start)
    if expect is not None and resp.status_code != int(expect):
        return _result(monitor, "fail", f"status {resp.status_code} != expected {expect}", latency)
    if not (200 <= resp.status_code < 400):
        return _result(monitor, "fail", f"unexpected status {resp.status_code}", latency)
    return _result(monitor, "ok", f"status {resp.status_code}", latency)


def _check_tcp(monitor: Monitor) -> CheckResult:
    host, _, port = monitor.target.partition(":")
    if not host or not port:
        return _result(monitor, "fail", "target must be host:port", None)
    start = time.monotonic()
    try:
        with socket.create_connection((host, int(port)), timeout=monitor.timeout):
            pass
    except OSError as exc:
        return _result(monitor, "fail", f"connection failed: {exc}", _elapsed_ms(start))
    return _result(monitor, "ok", "connection ok", _elapsed_ms(start))


def _check_disk(monitor: Monitor) -> CheckResult:
    path = monitor.target or "/"
    max_percent = float(monitor.options.get("max_percent", 90))
    try:
        used = psutil.disk_usage(path).percent
    except OSError as exc:
        return _result(monitor, "fail", f"cannot read disk: {exc}", None)
    if used >= max_percent:
        return _result(monitor, "fail", f"disk {used:.0f}% >= {max_percent:.0f}%", None)
    return _result(monitor, "ok", f"disk {used:.0f}% used", None)


def _check_cpu(monitor: Monitor) -> CheckResult:
    max_percent = float(monitor.options.get("max_percent", 90))
    try:
        used = psutil.cpu_percent(interval=1.0)
    except Exception as exc:  # noqa: BLE001 — surface any psutil failure as a failed check
        return _result(monitor, "fail", f"cannot read cpu: {exc}", None)
    if used >= max_percent:
        return _result(monitor, "fail", f"cpu {used:.0f}% >= {max_percent:.0f}%", None)
    return _result(monitor, "ok", f"cpu {used:.0f}%", None)


def _check_memory(monitor: Monitor) -> CheckResult:
    max_percent = float(monitor.options.get("max_percent", 90))
    try:
        used = psutil.virtual_memory().percent
    except Exception as exc:  # noqa: BLE001
        return _result(monitor, "fail", f"cannot read memory: {exc}", None)
    if used >= max_percent:
        return _result(monitor, "fail", f"memory {used:.0f}% >= {max_percent:.0f}%", None)
    return _result(monitor, "ok", f"memory {used:.0f}%", None)


def _result(monitor: Monitor, status: str, message: str, latency: float | None) -> CheckResult:
    return CheckResult(
        monitor_id=monitor.id,
        monitor_type=monitor.type,
        target=monitor.target,
        status=status,
        latency_ms=latency,
        message=message,
    )


def _elapsed_ms(start: float) -> float:
    return round((time.monotonic() - start) * 1000.0, 2)
