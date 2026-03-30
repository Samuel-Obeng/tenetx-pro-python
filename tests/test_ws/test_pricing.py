"""Tests for the pricing WebSocket client."""

import json
from unittest.mock import AsyncMock, patch

import pytest
import websockets.exceptions

from tenetx.config import TenetXConfig
from tenetx.ws.pricing import PricingWebSocket

WS_CONNECT = "tenetx.ws.pricing.websockets.asyncio.client.connect"


def _config() -> TenetXConfig:
    return TenetXConfig(
        email="test@example.com",
        password="testpass",
        rest_base_url="https://test.example.com/mob",
        pricing_ws_url="ws://localhost:9999/ws",
        ws_max_retries=2,
        ws_base_delay=0.01,
    )


@pytest.mark.asyncio
async def test_pricing_ws_subscribe_and_iterate():
    mock_ws = AsyncMock()
    mock_ws.recv = AsyncMock(
        side_effect=[
            json.dumps({"symbol": "BTC/USD", "bid": 43000, "ask": 43100}),
            json.dumps({"symbol": "ETH/USD", "bid": 3000, "ask": 3010}),
        ]
    )
    mock_ws.send = AsyncMock()
    mock_ws.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_ws

        ws = PricingWebSocket(
            _config(), user_id="test-user", pairs=["BTC/USD", "ETH/USD"]
        )
        await ws.__aenter__()

        # Verify subscription message was sent
        mock_ws.send.assert_called_once()
        sent = json.loads(mock_ws.send.call_args[0][0])
        assert sent["request"] == "ws-prices-settings"
        assert sent["pairs"] == ["BTC/USD", "ETH/USD"]

        # Iterate ticks
        tick1 = await ws.__anext__()
        assert tick1.symbol == "BTC/USD"

        tick2 = await ws.__anext__()
        assert tick2.symbol == "ETH/USD"

        await ws.__aexit__(None, None, None)
        mock_ws.close.assert_called_once()


@pytest.mark.asyncio
async def test_pricing_ws_reconnect_on_disconnect():
    """Should reconnect and re-subscribe after connection drop."""
    mock_ws1 = AsyncMock()
    mock_ws1.recv = AsyncMock(
        side_effect=[
            json.dumps({"symbol": "BTC/USD", "bid": 43000, "ask": 43100}),
            websockets.exceptions.ConnectionClosed(None, None),
        ]
    )
    mock_ws1.send = AsyncMock()
    mock_ws1.close = AsyncMock()

    mock_ws2 = AsyncMock()
    mock_ws2.recv = AsyncMock(
        return_value=json.dumps({"symbol": "BTC/USD", "bid": 43200, "ask": 43300})
    )
    mock_ws2.send = AsyncMock()
    mock_ws2.close = AsyncMock()

    with patch(WS_CONNECT, new_callable=AsyncMock) as mock_connect:
        mock_connect.side_effect = [mock_ws1, mock_ws2]

        ws = PricingWebSocket(
            _config(), user_id="test-user", pairs=["BTC/USD"]
        )
        await ws.__aenter__()

        # First tick works
        tick1 = await ws.__anext__()
        assert tick1.symbol == "BTC/USD"

        # Second recv triggers disconnect + reconnect
        tick2 = await ws.__anext__()
        assert tick2.symbol == "BTC/USD"
        assert tick2.bid == 43200

        # Verify re-subscription happened on second ws
        assert mock_ws2.send.call_count == 1
        resub = json.loads(mock_ws2.send.call_args[0][0])
        assert resub["request"] == "ws-prices-settings"

        await ws.__aexit__(None, None, None)
