"""Tests for config parsing and validation."""

import pytest

from pulsewatch.config import ConfigError, load_config, parse_config


def test_valid_config(sample_config):
    assert len(sample_config.monitors) == 3
    assert sample_config.settings.storage == ":memory:"
    assert sample_config.monitors[0].interval == 30


def test_missing_id_raises():
    with pytest.raises(ConfigError):
        parse_config({"monitors": [{"type": "http", "target": "x"}]})


def test_duplicate_id_raises():
    with pytest.raises(ConfigError):
        parse_config(
            {
                "monitors": [
                    {"id": "a", "type": "http", "target": "x"},
                    {"id": "a", "type": "http", "target": "y"},
                ]
            }
        )


def test_bad_type_raises():
    with pytest.raises(ConfigError):
        parse_config({"monitors": [{"id": "a", "type": "magic", "target": "x"}]})


def test_non_positive_interval_raises():
    with pytest.raises(ConfigError):
        parse_config({"monitors": [{"id": "a", "type": "http", "target": "x", "interval": 0}]})


def test_webhook_requires_url():
    with pytest.raises(ConfigError):
        parse_config({"alerts": {"webhook": {"on_failure": True}}})


def test_load_missing_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "does-not-exist.yaml")


def test_defaults_applied():
    cfg = parse_config({"monitors": [{"id": "a", "type": "http", "target": "x"}]})
    assert cfg.monitors[0].name == "a"  # defaults to id
    assert cfg.monitors[0].timeout == 10  # default_timeout
