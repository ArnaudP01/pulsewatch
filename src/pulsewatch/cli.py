"""Command-line interface (click): run, once, report, validate."""

from __future__ import annotations

import contextlib
import logging
import sys

import click
from rich.console import Console

from . import __version__
from .alerting import AlertManager, WebhookNotifier
from .config import Config, ConfigError, load_config
from .engine import run_loop, run_once
from .reporter import render_results_table, render_summary
from .storage import Storage


def _load(config_path: str) -> Config:
    try:
        return load_config(config_path)
    except ConfigError as exc:
        click.echo(f"config error: {exc}", err=True)
        sys.exit(2)


def _build_alerter(config: Config) -> AlertManager:
    notifiers = [
        WebhookNotifier(a.url, on_failure=a.on_failure, on_recovery=a.on_recovery)
        for a in config.alerts
    ]
    return AlertManager(notifiers)


def _force_utf8_stdio() -> None:
    # Windows legacy consoles default to cp1252 and crash on non-ASCII glyphs.
    # Switch to UTF-8 with safe replacement so the CLI never raises UnicodeEncodeError.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            with contextlib.suppress(ValueError, OSError):
                stream.reconfigure(encoding="utf-8", errors="replace")


@click.group()
@click.version_option(__version__, prog_name="pulsewatch")
def cli() -> None:
    """PulseWatch — lightweight service health monitoring."""
    _force_utf8_stdio()


@cli.command()
@click.option(
    "--config", "config_path", default="config.yaml", type=click.Path(), help="Path to config file."
)
@click.option("--once", is_flag=True, help="Run checks a single time instead of looping.")
def run(config_path: str, once: bool) -> None:
    """Run the monitoring loop (or a single pass with --once)."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    config = _load(config_path)
    storage = Storage(config.settings.storage)
    alerter = _build_alerter(config)
    run_loop(config, storage, alerter, once=once)


@cli.command()
@click.option("--config", "config_path", default="config.yaml", type=click.Path())
def once(config_path: str) -> None:
    """Run all checks exactly once and print a report."""
    config = _load(config_path)
    storage = Storage(config.settings.storage)
    results = run_once(config, storage, _build_alerter(config))
    render_results_table(results)
    render_summary(storage.counts())


@cli.command()
@click.option("--config", "config_path", default="config.yaml", type=click.Path())
@click.option("--monitor", default=None, help="Filter to a single monitor id.")
@click.option("--limit", default=50, type=int, help="Number of rows to show.")
def report(config_path: str, monitor: str | None, limit: int) -> None:
    """Print a status report from stored history."""
    config = _load(config_path)
    storage = Storage(config.settings.storage)
    render_results_table(storage.recent(monitor_id=monitor, limit=limit))
    render_summary(storage.counts())


@cli.command()
@click.option("--config", "config_path", default="config.yaml", type=click.Path())
def validate(config_path: str) -> None:
    """Validate the config file without running any checks."""
    config = _load(config_path)
    console = Console()
    console.print(
        f"[green]valid[/green] — {len(config.monitors)} monitor(s), "
        f"{len(config.alerts)} alert target(s)"
    )
    for m in config.monitors:
        console.print(f"  - {m.id} ({m.type}) -> {m.target or 'system'}")


if __name__ == "__main__":
    cli()
