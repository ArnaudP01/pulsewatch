"""Shared pytest fixtures."""

import pytest

from pulsewatch.config import Config, parse_config


@pytest.fixture
def sample_config() -> Config:
    return parse_config(
        {
            "settings": {"default_interval": 30, "storage": ":memory:"},
            "monitors": [
                {
                    "id": "web",
                    "type": "http",
                    "target": "https://example.com",
                    "options": {"expect_status": 200},
                },
                {"id": "tcp", "type": "tcp", "target": "example.com:80"},
                {"id": "disk", "type": "disk", "target": "/", "options": {"max_percent": 99}},
            ],
        }
    )
