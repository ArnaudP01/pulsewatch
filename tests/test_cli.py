"""Smoke tests for the CLI (no real network: validate / report / version)."""

from click.testing import CliRunner

from pulsewatch.cli import cli

_VALID = (
    "settings:\n"
    "  storage: ':memory:'\n"
    "monitors:\n"
    "  - id: a\n"
    "    type: http\n"
    "    target: https://example.com\n"
    "    options:\n"
    "      expect_status: 200\n"
)


def test_validate_valid_config(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text(_VALID)
    result = CliRunner().invoke(cli, ["validate", "--config", str(cfg)])
    assert result.exit_code == 0
    assert "valid" in result.output
    assert "a (http)" in result.output


def test_validate_missing_file(tmp_path):
    result = CliRunner().invoke(cli, ["validate", "--config", str(tmp_path / "nope.yaml")])
    assert result.exit_code == 2


def test_report_empty(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("settings:\n  storage: ':memory:'\nmonitors: []\n")
    result = CliRunner().invoke(cli, ["report", "--config", str(cfg)])
    assert result.exit_code == 0
    assert "Totals" in result.output


def test_version():
    result = CliRunner().invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "pulsewatch" in result.output.lower()
