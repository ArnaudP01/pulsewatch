"""Core data models: a Monitor definition and a CheckResult."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

SUPPORTED_TYPES = {"http", "tcp", "disk", "cpu", "memory"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Monitor:
    """A single thing to watch.

    `target` is a URL (http), host:port (tcp), a filesystem path (disk),
    or empty (cpu/memory, which read system metrics).
    """

    id: str
    type: str
    target: str = ""
    name: str = ""
    interval: int = 30  # seconds between checks
    timeout: int = 10
    options: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("monitor 'id' is required")
        if self.type not in SUPPORTED_TYPES:
            raise ValueError(f"unsupported monitor type: {self.type!r}")
        if self.interval <= 0:
            raise ValueError("monitor 'interval' must be positive")


@dataclass(frozen=True)
class CheckResult:
    monitor_id: str
    monitor_type: str
    target: str
    status: str  # "ok" | "fail"
    latency_ms: float | None
    message: str
    timestamp: str = field(default_factory=_now_iso)

    @property
    def ok(self) -> bool:
        return self.status == "ok"
