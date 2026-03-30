"""Shared helpers for sync and async clients."""

from __future__ import annotations

import time
from typing import Any

from tenetx.auth import AuthManager
from tenetx.exceptions import APIError, AuthenticationError, OrderError


def build_auth_params(
    auth: AuthManager, recv_window: int
) -> dict[str, str | int]:
    """Build authentication query parameters."""
    token, timestamp = auth.generate_rest_token()
    return {"token": token, "timestamp": timestamp, "recvWindow": recv_window}


def check_response(data: Any, *, raw: bool = False) -> dict[str, Any]:
    """Validate API response and return the body."""
    if raw:
        result: dict[str, Any] = data
        return result

    if isinstance(data, dict):
        success = data.get("success")
        if success == 0 or success is None and "code" in data:
            code = data.get("code")
            msg = data.get("msg", "Unknown API error")
            if code == -1 or "auth" in msg.lower() or "key" in msg.lower():
                raise AuthenticationError(msg)
            raise APIError(msg, code=code, response_body=data)

    checked: dict[str, Any] = data
    return checked


def validate_order_amounts(
    amount: Any, contra_amount: Any
) -> None:
    """Validate amount XOR contraAmount before network call."""
    if amount is not None and contra_amount is not None:
        raise OrderError("Specify amount OR contra_amount, not both")
    if amount is None and contra_amount is None:
        raise OrderError("One of amount or contra_amount is required")


def retry_delay(attempt: int, base_delay: float) -> float:
    """Calculate exponential backoff delay."""
    delay: float = base_delay * (2 ** attempt)
    return delay


def sleep_retry(attempt: int, base_delay: float) -> None:
    """Sleep for exponential backoff (sync)."""
    time.sleep(retry_delay(attempt, base_delay))
