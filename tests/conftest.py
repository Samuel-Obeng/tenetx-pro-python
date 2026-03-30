"""Shared test fixtures."""

import pytest

from tenetx.config import TenetXConfig


@pytest.fixture
def config() -> TenetXConfig:
    return TenetXConfig(
        email="test@example.com",
        password="testpass123",
        rest_base_url="https://test.example.com/mob",
    )
