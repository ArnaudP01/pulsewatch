"""Load and validate the YAML configuration into typed objects."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .models import Monitor


class ConfigError(ValueError):
    """Raised when the configuration is missing or invalid."""


@dataclass
class WebhookAlertConfig:
    url: str
    on_failure: bool = True
    on_recovery: bool = True


@dataclass
class Settings:
    default_interval: int = 30
    default_timeout: int = 10
    storage: str = "pulsewatch.db"
    on_failure_only: bool = True


@dataclass
class Config:
    settings: Settings = field(default_factory=Settings)
    alerts: list[WebhookAlertConfig] = field(default_factory=list)
    monitors: list[Monitor] = field(default_factory=list)


def load_config(path: str | Path) -> Config:
    """Read a YAML file from disk and parse it."""
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"config file not found: {p}")
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ConfigError("config root must be a mapping")
    return parse_config(raw)


def parse_config(raw: dict[str, Any]) -> Config:
    """Parse an already-loaded config mapping (useful for tests)."""
    settings = _parse_settings(raw.get("settings") or {})
    alerts = _parse_alerts(raw.get("alerts") or {})
    monitors = _parse_monitors(raw.get("monitors") or [], settings)
    return Config(settings=settings, alerts=alerts, monitors=monitors)


def _parse_settings(raw: dict[str, Any]) -> Settings:
    return Settings(
        default_interval=int(raw.get("default_interval", 30)),
        default_timeout=int(raw.get("default_timeout", 10)),
        storage=str(raw.get("storage", "pulsewatch.db")),
        on_failure_only=bool(raw.get("on_failure_only", True)),
    )


def _parse_alerts(raw: dict[str, Any]) -> list[WebhookAlertConfig]:
    alerts: list[WebhookAlertConfig] = []
    webhook = raw.get("webhook")
    if webhook:
        url = webhook.get("url")
        if not url:
            raise ConfigError("webhook alert requires a 'url'")
        alerts.append(
            WebhookAlertConfig(
                url=str(url),
                on_failure=bool(webhook.get("on_failure", True)),
                on_recovery=bool(webhook.get("on_recovery", True)),
            )
        )
    return alerts


def _parse_monitors(raw: list[Any], settings: Settings) -> list[Monitor]:
    monitors: list[Monitor] = []
    seen: set[str] = set()
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ConfigError(f"monitor #{i} must be a mapping")
        mid = str(item.get("id", "")).strip()
        if not mid:
            raise ConfigError(f"monitor #{i} is missing 'id'")
        if mid in seen:
            raise ConfigError(f"duplicate monitor id: {mid}")
        seen.add(mid)
        try:
            monitors.append(
                Monitor(
                    id=mid,
                    name=str(item.get("name", mid)),
                    type=str(item.get("type", "")),
                    target=str(item.get("target", "")),
                    interval=int(item.get("interval", settings.default_interval)),
                    timeout=int(item.get("timeout", settings.default_timeout)),
                    options=dict(item.get("options") or {}),
                )
            )
        except ValueError as exc:
            raise ConfigError(f"monitor '{mid}' is invalid: {exc}") from exc
    return monitors
