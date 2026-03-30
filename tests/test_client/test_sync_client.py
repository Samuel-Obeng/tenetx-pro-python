"""Tests for synchronous client using respx mocks."""

from decimal import Decimal

import httpx
import pytest
import respx
from httpx import Response

from tenetx.client.sync_client import TenetXClient
from tenetx.config import TenetXConfig
from tenetx.enums import OrderSide, OrderType
from tenetx.exceptions import OrderError


def _config() -> TenetXConfig:
    return TenetXConfig(
        email="test@example.com",
        password="testpass",
        rest_base_url="https://mock.test/mob",
        max_retries=0,  # disable retry in tests for simplicity
    )


def _mock_ping() -> None:
    """Mock /ping for clock sync."""
    respx.get("https://mock.test/mob/ping").mock(
        return_value=Response(200, json={"serverTime": 1649337513})
    )


@respx.mock
def test_ping():
    respx.get("https://mock.test/mob/ping").mock(
        return_value=Response(
            200, json={"serverTime": 1649337513, "serverHost": "bo.tenetx.xyz"}
        )
    )
    with TenetXClient(_config()) as client:
        data = client.ping()
    assert data["serverTime"] == 1649337513


@respx.mock
def test_get_balances():
    _mock_ping()
    respx.get("https://mock.test/mob/balance").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {
                    "card": [{"code": "USD", "available": 1000, "locked": 0}],
                    "mbi": [],
                    "wallet": [],
                },
            },
        )
    )
    with TenetXClient(_config()) as client:
        balances = client.get_balances()
    assert len(balances.card) == 1
    assert balances.card[0].code == "USD"


@respx.mock
def test_get_profile():
    _mock_ping()
    respx.get("https://mock.test/mob/user/profile").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {"email": "test@example.com", "first_name": "John"},
            },
        )
    )
    with TenetXClient(_config()) as client:
        profile = client.get_profile()
    assert profile.email == "test@example.com"
    assert profile.first_name == "John"


@respx.mock
def test_get_currencies():
    _mock_ping()
    respx.get("https://mock.test/mob/currency").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [
                    {"id": 1, "code": "BTC", "title": "Bitcoin", "bid": 43000, "ask": 43100}
                ],
            },
        )
    )
    with TenetXClient(_config()) as client:
        currencies = client.get_currencies()
    assert len(currencies) == 1
    assert currencies[0].code == "BTC"


@respx.mock
def test_get_tickers():
    _mock_ping()
    respx.get("https://mock.test/mob/tickers").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [{"symbol": "BTC/USD", "bid": 43000, "ask": 43100}],
            },
        )
    )
    with TenetXClient(_config()) as client:
        tickers = client.get_tickers()
    assert len(tickers) == 1
    assert tickers[0].symbol == "BTC/USD"


@respx.mock
def test_get_ticker():
    _mock_ping()
    respx.get("https://mock.test/mob/ticker").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {"symbol": "BTC/USD", "token": "BTC", "bid": 43000, "ask": 43100},
            },
        )
    )
    with TenetXClient(_config()) as client:
        ticker = client.get_ticker("BTC/USD")
    assert ticker.symbol == "BTC/USD"


@respx.mock
def test_cancel_order():
    _mock_ping()
    respx.get("https://mock.test/mob/cancelOrder").mock(
        return_value=Response(
            200, json={"success": 1, "apiOrderId": "abc123", "status": "canceled"}
        )
    )
    with TenetXClient(_config()) as client:
        resp = client.cancel_order("abc123")
    assert resp.status == "canceled"


@respx.mock
def test_get_open_orders():
    _mock_ping()
    respx.get("https://mock.test/mob/openOrders").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [
                    {"apiOrderId": "ord1", "symbol": "BTC/USD", "side": "buy", "price": 43000}
                ],
            },
        )
    )
    with TenetXClient(_config()) as client:
        orders = client.get_open_orders()
    assert len(orders) == 1
    assert orders[0].apiOrderId == "ord1"


@respx.mock
def test_get_fees():
    _mock_ping()
    respx.get("https://mock.test/mob/fees").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [{"id": 1, "title": "Fixed", "fee_type_id": 1}],
            },
        )
    )
    with TenetXClient(_config()) as client:
        fees = client.get_fees()
    assert len(fees) == 1
    assert fees[0].title == "Fixed"


@respx.mock
def test_place_order():
    _mock_ping()
    respx.post("https://mock.test/mob/order").mock(
        return_value=Response(200, json={"success": 1, "msg": "ok", "body": {"orderId": "x1"}})
    )
    with TenetXClient(_config()) as client:
        result = client.place_order(
            symbol="BTC/USD",
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            price=Decimal("43000"),
            amount=Decimal("0.01"),
        )
    assert result["body"]["orderId"] == "x1"


@respx.mock
def test_get_order_history():
    _mock_ping()
    respx.get("https://mock.test/mob/historyOrders").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": [{"apiOrderId": "h1", "status_id": 9}],
                "page": {"count": 1, "rows": 1, "limit": 25},
            },
        )
    )
    with TenetXClient(_config()) as client:
        orders, page_info = client.get_order_history(status_id="9")
    assert len(orders) == 1
    assert page_info is not None
    assert page_info.count == 1


# --- Order validation tests ---


def test_place_order_both_amounts_raises():
    """Should fail client-side before making any network call."""
    with TenetXClient(_config()) as client:
        with pytest.raises(OrderError, match="not both"):
            client.place_order(
                symbol="BTC/USD",
                side=OrderSide.BUY,
                order_type=OrderType.LIMIT,
                price=Decimal("43000"),
                amount=Decimal("0.1"),
                contra_amount=Decimal("1000"),
            )


def test_place_order_no_amount_raises():
    """Should fail client-side before making any network call."""
    with TenetXClient(_config()) as client:
        with pytest.raises(OrderError, match="required"):
            client.place_order(
                symbol="BTC/USD",
                side=OrderSide.BUY,
                order_type=OrderType.LIMIT,
                price=Decimal("43000"),
            )


# --- Retry tests ---


@respx.mock
def test_get_retries_on_transport_error():
    """GET methods should retry on transient errors."""
    config = TenetXConfig(
        email="test@example.com",
        password="testpass",
        rest_base_url="https://mock.test/mob",
        max_retries=2,
        retry_base_delay=0.01,
    )
    _mock_ping()
    route = respx.get("https://mock.test/mob/balance")
    route.side_effect = [
        httpx.ConnectError("connection refused"),
        Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {"card": [], "mbi": [], "wallet": []},
            },
        ),
    ]
    with TenetXClient(config) as client:
        balances = client.get_balances()
    assert balances.card == []
    assert route.call_count == 2


# --- Clock sync tests ---


@respx.mock
def test_clock_sync_on_first_auth_request():
    """First authenticated request should trigger /ping for clock sync."""
    ping_route = respx.get("https://mock.test/mob/ping").mock(
        return_value=Response(200, json={"serverTime": 1649337513})
    )
    respx.get("https://mock.test/mob/balance").mock(
        return_value=Response(
            200,
            json={
                "success": 1,
                "msg": "ok",
                "body": {"card": [], "mbi": [], "wallet": []},
            },
        )
    )
    with TenetXClient(_config()) as client:
        client.get_balances()
        assert client._auth.clock_synced
        # Second call should NOT trigger another ping
        call_count_after_first = ping_route.call_count
        client.get_balances()
        assert ping_route.call_count == call_count_after_first
