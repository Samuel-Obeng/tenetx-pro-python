"""Tests for the RFQ WebSocket client."""

import json
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

from tenetx.config import TenetXConfig
from tenetx.enums import RFQAction
from tenetx.exceptions import OrderError
from tenetx.models.ws import QuoteRef
from tenetx.ws.rfq import RFQWebSocket

WS_CONNECT = "tenetx.ws.rfq.websockets.asyncio.client.connect"


def _config() -> TenetXConfig:
    return TenetXConfig(
        email="test@example.com",
        password="testpass",
        rest_base_url="https://test.example.com/mob",
        rfq_ws_url="wss://localhost:9999/v1",
        ws_max_retries=2,
        ws_base_delay=0.01,
    )


@pytest.mark.asyncio
async def test_rfq_request_quote():
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.recv = AsyncMock(
        return_value=json.dumps(
            {
                "messageType": "QUOTE_RESPONSE",
                "quoteRef": {"id": "q-123", "version": 1},
                "status": "OPEN",
                "price": 43500.5,
            }
        )
    )
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        quote = await rfq.request_quote(
            "BTC", "USD", RFQAction.BUY_BASE, Decimal("0.1")
        )
        assert quote.status == "OPEN"
        assert quote.quoteRef is not None
        assert quote.quoteRef.id == "q-123"

        # Quote should be tracked as open
        assert "q-123" in rfq._open_quotes

        await rfq.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_rfq_execute_trade():
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()

    # First call: quote response, second call: trade response
    mock_ws.recv = AsyncMock(
        side_effect=[
            json.dumps(
                {
                    "messageType": "QUOTE_RESPONSE",
                    "quoteRef": {"id": "q-123", "version": 1},
                    "status": "OPEN",
                    "price": 43500,
                }
            ),
            json.dumps(
                {
                    "messageType": "TRADE_RESPONSE",
                    "tradeRef": "t-456",
                    "status": "FILLED",
                    "price": 43500,
                    "quantity": 0.1,
                    "totalAmount": 4350,
                }
            ),
        ]
    )

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        # Request quote first (to track it)
        quote = await rfq.request_quote(
            "BTC", "USD", RFQAction.BUY_BASE, Decimal("0.1")
        )
        assert quote.quoteRef is not None

        # Execute trade
        trade = await rfq.execute_trade(quote.quoteRef)
        assert trade.status == "FILLED"
        assert trade.tradeRef == "t-456"

        # Quote should be consumed (removed from tracking)
        assert "q-123" not in rfq._open_quotes

        # Verify the sent trade message
        last_sent = json.loads(mock_ws.send.call_args[0][0])
        assert last_sent["messageType"] == "TRADE_REQUEST"
        assert last_sent["responseQuoteRef"]["id"] == "q-123"

        await rfq.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_rfq_get_server_time():
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.recv = AsyncMock(
        return_value=json.dumps(
            {"messageType": "TIME_RESPONSE", "timeMs": 1640988000000}
        )
    )
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()
        ts = await rfq.get_server_time()
        assert ts == 1640988000000
        await rfq.__aexit__(None, None, None)


# --- Quote state tracking tests ---


@pytest.mark.asyncio
async def test_rfq_trade_against_untracked_quote_raises():
    """Executing trade on an unknown quote should raise OrderError."""
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        unknown_ref = QuoteRef(id="unknown-id", version=1)
        with pytest.raises(OrderError, match="not open"):
            await rfq.execute_trade(unknown_ref)

        await rfq.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_rfq_trade_against_stale_version_raises():
    """Trade with wrong quote version should raise OrderError."""
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.recv = AsyncMock(
        return_value=json.dumps(
            {
                "messageType": "QUOTE_RESPONSE",
                "quoteRef": {"id": "q-200", "version": 2},
                "status": "OPEN",
                "price": 100,
            }
        )
    )
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        await rfq.request_quote(
            "BTC", "USD", RFQAction.BUY_BASE, Decimal("1")
        )

        stale_ref = QuoteRef(id="q-200", version=1)  # wrong version
        with pytest.raises(OrderError, match="version mismatch"):
            await rfq.execute_trade(stale_ref)

        await rfq.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_rfq_close_quote_removes_from_tracking():
    """Closing a quote should remove it from open quotes."""
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()

    mock_ws.recv = AsyncMock(
        side_effect=[
            json.dumps(
                {
                    "messageType": "QUOTE_RESPONSE",
                    "quoteRef": {"id": "q-300", "version": 1},
                    "status": "OPEN",
                    "price": 50000,
                }
            ),
            json.dumps({"messageType": "QUOTE_CLOSE_RESPONSE", "status": "CLOSED"}),
        ]
    )

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        quote = await rfq.request_quote(
            "BTC", "USD", RFQAction.SELL_BASE, Decimal("0.5")
        )
        assert quote.quoteRef is not None
        assert "q-300" in rfq._open_quotes

        await rfq.close_quote(quote.quoteRef)
        assert "q-300" not in rfq._open_quotes

        await rfq.__aexit__(None, None, None)


@pytest.mark.asyncio
async def test_rfq_rejected_quote_not_tracked():
    """A rejected quote should not be tracked as open."""
    mock_ws = AsyncMock()
    mock_ws.send = AsyncMock()
    mock_ws.recv = AsyncMock(
        return_value=json.dumps(
            {
                "messageType": "QUOTE_RESPONSE",
                "quoteRef": {"id": "q-400", "version": 1},
                "status": "REJECTED",
                "reason": "Insufficient liquidity",
            }
        )
    )
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        rfq = RFQWebSocket(_config())
        await rfq.__aenter__()

        quote = await rfq.request_quote(
            "ETH", "USD", RFQAction.BUY_BASE, Decimal("10")
        )
        assert quote.status == "REJECTED"
        assert "q-400" not in rfq._open_quotes

        await rfq.__aexit__(None, None, None)
