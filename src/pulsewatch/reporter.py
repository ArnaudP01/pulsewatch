"""Render results and summaries as a rich table."""

from __future__ import annotations

from rich.console import Console
from rich.table import Table

from .models import CheckResult


def render_results_table(results: list[CheckResult], console: Console | None = None) -> None:
    console = console or Console()
    table = Table(title="PulseWatch — results")
    table.add_column("Monitor", style="bold")
    table.add_column("Type")
    table.add_column("Status")
    table.add_column("Latency", justify="right")
    table.add_column("Message", overflow="fold")
    table.add_column("Timestamp", style="dim")
    for r in results:
        status = "[green]ok[/green]" if r.ok else "[red]FAIL[/red]"
        latency = f"{r.latency_ms:.0f} ms" if r.latency_ms is not None else "-"
        table.add_row(r.monitor_id, r.monitor_type, status, latency, r.message, r.timestamp)
    console.print(table)


def render_summary(counts: dict[str, int], console: Console | None = None) -> None:
    console = console or Console()
    console.print(
        f"[bold]Totals:[/bold] {counts['total']} checks "
        f"([green]{counts['ok']} ok[/green], [red]{counts['fail']} failures[/red])"
    )
