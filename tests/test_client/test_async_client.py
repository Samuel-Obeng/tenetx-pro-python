"""Tests for async client using respx mocks."""

import pytest
import respx
from httpx import Response

from tenetx.client.async_client import AsyncTenetXClient
from tenetx.config import TenetXConfig


def _config() -> TenetXConfig:
    return TenetXConfig(
        email="test@example.com",
        password="testpass",
        rest_base_url="https://mock.test/mob",
        max_retries=0,
    )


def _mock_ping() -> None:
    respx.get("https://mock.test/mob/ping").mock(
        return_value=Response(200, json={"serverTime": 1649337513})
    )


@pytest.mark.asyncio
@respx.mock
async def test_ping():
    respx.get("https://mock.test/mob/ping").mock(
        return_value=Response(200, json={"serverTime": 1649337513})
    )
    async with AsyncTenetXClient(_config()) as client:
        data = await client.ping()
    assert data["serverTime"] == 1649337513


@pytest.mark.asyncio
@respx.mock
async def test_get_balances():
    _mock_ping()
    respx.get("https://mock.test/mob/balance").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {
                    "card": [{"code": "BTC", "available": 1.5, "locked": 0}],
                    "mbi": [],
                    "wallet": [],
                },
            },
        )
    )
    async with AsyncTenetXClient(_config()) as client:
        balances = await client.get_balances()
    assert len(balances.card) == 1
    assert balances.card[0].code == "BTC"


@pytest.mark.asyncio
@respx.mock
async def test_get_profile():
    _mock_ping()
    respx.get("https://mock.test/mob/user/profile").mock(
        return_value=Response(
            200,
            json={"success": 1, "msg": "ok", "body": {"email": "a@b.com", "username": "ab"}},
        )
    )
    async with AsyncTenetXClient(_config()) as client:
        profile = await client.get_profile()
    assert profile.username == "ab"


@pytest.mark.asyncio
@respx.mock
async def test_get_tickers():
    _mock_ping()
    respx.get("https://mock.test/mob/tickers").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [{"symbol": "ETH/USD", "bid": 3000, "ask": 3010}],
            },
        )
    )
    async with AsyncTenetXClient(_config()) as client:
        tickers = await client.get_tickers()
    assert tickers[0].symbol == "ETH/USD"


@pytest.mark.asyncio
@respx.mock
async def test_cancel_order():
    _mock_ping()
    respx.get("https://mock.test/mob/cancelOrder").mock(
        return_value=Response(200, json={"success": 1, "apiOrderId": "x", "status": "canceled"})
    )
    async with AsyncTenetXClient(_config()) as client:
        resp = await client.cancel_order("x")
    assert resp.status == "canceled"


@pytest.mark.asyncio
@respx.mock
async def test_get_fees():
    _mock_ping()
    respx.get("https://mock.test/mob/fees").mock(
        return_value=Response(
            200,
            json={"success": 1, "msg": "ok", "body": [{"id": 8, "title": "Zero Fee"}]},
        )
    )
    async with AsyncTenetXClient(_config()) as client:
        fees = await client.get_fees()
    assert fees[0].title == "Zero Fee"


@pytest.mark.asyncio
@respx.mock
async def test_clock_sync_on_first_auth_request():
    _mock_ping()
    respx.get("https://mock.test/mob/currency").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [{"id": 1, "code": "BTC", "title": "Bitcoin", "bid": 1, "ask": 1}],
            },
        )
    )
    async with AsyncTenetXClient(_config()) as client:
        await client.get_currencies()
        assert client._auth.clock_synced
