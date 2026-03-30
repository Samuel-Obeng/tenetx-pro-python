"""TenetX authentication layer.

Manages token generation with:
- Cached md5(password) hash (computed once)
- Clock sync via /ping endpoint (offset applied to all timestamps)
- Two token formulas: REST (with timestamp) and WS (without)
"""

from __future__ import annotations

import hashlib
import time


def _md5(value: str) -> str:
    return hashlib.md5(value.encode()).hexdigest()


class AuthManager:
    """Handles token generation with password hash caching and clock sync.

    The md5(password) is computed once at initialization. Clock offset is
    determined on first use via sync_clock() and applied to all subsequent
    timestamps.
    """

    def __init__(self, email: str, password: str) -> None:
        self._email = email
        self._password_hash = _md5(password)
        self._clock_offset: int = 0
        self._clock_synced: bool = False

    @property
    def clock_synced(self) -> bool:
        return self._clock_synced

    def sync_clock(self, server_time: int) -> None:
        """Calculate and store clock offset from server time.

        Args:
            server_time: Server timestamp in seconds (from /mob/ping).
        """
        local_time = int(time.time())
        self._clock_offset = server_time - local_time
        self._clock_synced = True

    def _current_timestamp(self) -> int:
        """Return the current time adjusted by clock offset."""
        return int(time.time()) + self._clock_offset

    def generate_rest_token(
        self, timestamp: int | None = None
    ) -> tuple[str, int]:
        """Generate a REST API auth token.

        Returns:
            Tuple of (token, timestamp) to pass as query parameters.
        """
        if timestamp is None:
            timestamp = self._current_timestamp()
        token = _md5(f"{self._email}:{self._password_hash}:{timestamp}")
        return token, timestamp

    def generate_ws_token(self) -> str:
        """Generate a WebSocket auth token (no timestamp component)."""
        return _md5(f"{self._email}:{self._password_hash}")


# --- Convenience functions for backward compatibility ---


def generate_rest_token(
    email: str, password: str, timestamp: int | None = None
) -> tuple[str, int]:
    """Generate a REST API auth token (stateless convenience function)."""
    mgr = AuthManager(email, password)
    return mgr.generate_rest_token(timestamp)


def generate_ws_token(email: str, password: str) -> str:
    """Generate a WebSocket auth token (stateless convenience function)."""
    return AuthManager(email, password).generate_ws_token()
