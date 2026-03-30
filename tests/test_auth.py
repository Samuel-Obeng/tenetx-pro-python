"""Tests for auth module."""

import hashlib

from tenetx.auth import AuthManager, generate_rest_token, generate_ws_token


def _md5(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()


# --- AuthManager tests ---


class TestAuthManager:
    def test_password_hash_cached(self):
        """md5(password) should be computed once at init."""
        mgr = AuthManager("user@example.com", "super-secret")
        # Access the cached hash - it should match md5(password)
        expected = _md5("super-secret")
        assert mgr._password_hash == expected

    def test_rest_token_deterministic(self):
        mgr = AuthManager("user@example.com", "super-secret")
        token, ts = mgr.generate_rest_token(timestamp=1644443104)
        assert ts == 1644443104
        expected_pw_hash = _md5("super-secret")
        expected_token = _md5(f"user@example.com:{expected_pw_hash}:{1644443104}")
        assert token == expected_token

    def test_rest_token_auto_timestamp(self):
        mgr = AuthManager("a@b.com", "pass")
        token, ts = mgr.generate_rest_token()
        assert len(token) == 32
        assert ts > 0

    def test_ws_token(self):
        mgr = AuthManager("user@example.com", "super-secret")
        token = mgr.generate_ws_token()
        expected_pw_hash = _md5("super-secret")
        expected = _md5(f"user@example.com:{expected_pw_hash}")
        assert token == expected

    def test_ws_and_rest_tokens_differ(self):
        mgr = AuthManager("user@example.com", "pass")
        ws = mgr.generate_ws_token()
        rest, _ = mgr.generate_rest_token(timestamp=12345)
        assert ws != rest

    def test_clock_sync(self):
        mgr = AuthManager("a@b.com", "pass")
        assert not mgr.clock_synced

        # Simulate server being 10 seconds ahead
        import time

        server_time = int(time.time()) + 10
        mgr.sync_clock(server_time)

        assert mgr.clock_synced
        # Timestamp should now be approximately server_time
        _, ts = mgr.generate_rest_token()
        assert abs(ts - server_time) <= 1

    def test_clock_offset_applied_to_tokens(self):
        """After sync, tokens should use offset-adjusted time."""
        mgr = AuthManager("a@b.com", "pass")
        import time

        # Set server 100 seconds ahead
        real_now = int(time.time())
        mgr.sync_clock(real_now + 100)

        _, ts = mgr.generate_rest_token()
        # Timestamp should be ~100s ahead of real time
        assert ts >= real_now + 99


# --- Backward-compat convenience function tests ---


def test_generate_rest_token_deterministic():
    token, ts = generate_rest_token("user@example.com", "super-secret", timestamp=1644443104)
    assert ts == 1644443104
    expected_pw_hash = _md5("super-secret")
    expected_token = _md5(f"user@example.com:{expected_pw_hash}:{1644443104}")
    assert token == expected_token


def test_generate_rest_token_auto_timestamp():
    token, ts = generate_rest_token("a@b.com", "pass")
    assert len(token) == 32
    assert ts > 0


def test_generate_ws_token():
    token = generate_ws_token("user@example.com", "super-secret")
    expected_pw_hash = _md5("super-secret")
    expected = _md5(f"user@example.com:{expected_pw_hash}")
    assert token == expected
