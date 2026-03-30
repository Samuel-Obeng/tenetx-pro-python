"""TenetX SDK exceptions."""

from __future__ import annotations

from typing import Any


class TenetXError(Exception):
    """Base exception for all TenetX SDK errors."""


class AuthenticationError(TenetXError):
    """Raised when authentication fails (invalid credentials or expired token)."""


class APIError(TenetXError):
    """Raised when the API returns an error response."""

    def __init__(
        self,
        message: str,
        code: int | None = None,
        response_body: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.response_body = response_body
        super().__init__(message)


class OrderError(TenetXError):
    """Raised for order-related errors (placement, modification, cancellation)."""

    def __init__(self, message: str, api_order_id: str | None = None):
        self.api_order_id = api_order_id
        super().__init__(message)


class WebSocketError(TenetXError):
    """Raised for WebSocket connection or protocol errors."""
