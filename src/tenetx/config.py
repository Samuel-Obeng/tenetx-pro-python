"""TenetX SDK configuration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TenetXConfig:
    """Immutable configuration for the TenetX SDK."""

    email: str
    password: str
    rest_base_url: str
    pricing_ws_url: str | None = None
    rfq_ws_url: str | None = None
    recv_window: int = 5000
    timeout: float = 30.0
    max_retries: int = 3
    retry_base_delay: float = 0.5
    ws_max_retries: int = 5
    ws_base_delay: float = 1.0
