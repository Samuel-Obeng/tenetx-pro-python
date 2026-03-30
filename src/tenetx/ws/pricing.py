"""Pricing WebSocket client with reconnection support."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from typing import Any

import websockets
import websockets.asyncio.client
import websockets.exceptions

from tenetx.auth import AuthManager
from tenetx.config import TenetXConfig
from tenetx.exceptions import WebSocketError
from tenetx.models.ws import PriceTick

logger = logging.getLogger("tenetx.ws")


class PricingWebSocket:
    """Async context manager and iterator for real-time price ticks.

    Features automatic reconnection with exponential backoff and
    re-subscription to previously active pairs after reconnect.

    Usage::

        async with PricingWebSocket(config, user_id, ["BTC/USD"]) as ws:
            async for tick in ws:
                print(tick.symbol, tick.bid, tick.ask)
    """

    def __init__(
        self,
        config: TenetXConfig,
        user_id: str,
        pairs: list[str],
    ) -> None:
        self._config = config
        self._auth = AuthManager(config.email, config.password)
        self._user_id = user_id
        self._pairs = pairs
        self._ws: websockets.asyncio.client.ClientConnection | None = None
        self._closed = False

    async def _connect(self) -> None:
        """Establish WebSocket connection and send subscription."""
        url = self._config.pricing_ws_url
        if url is None:
            raise ValueError(
                "pricing_ws_url is required to use PricingWebSocket"
            )
        self._ws = await websockets.asyncio.client.connect(url)
        await self._subscribe()

    async def _subscribe(self) -> None:
        """Send subscription message for current pairs."""
        if self._ws is None:
            return
        token = self._auth.generate_ws_token()
        subscribe_msg: dict[str, Any] = {
            "request": "ws-prices-settings",
            "userId": self._user_id,
            "time": 2147483647,
            "token": token,
            "pairs": self._pairs,
        }
        await self._ws.send(json.dumps(subscribe_msg))

    async def _reconnect(self) -> bool:
        """Attempt reconnection with exponential backoff.

        Returns True if reconnected, False if max retries exceeded.
        """
        max_retries = self._config.ws_max_retries
        base_delay = self._config.ws_base_delay
        for attempt in range(max_retries):
            delay = base_delay * (2 ** attempt)
            logger.debug(
                "Pricing WS reconnect attempt %d/%d in %.1fs",
                attempt + 1, max_retries, delay,
            )
            await asyncio.sleep(delay)
            try:
                await self._connect()
                logger.debug("Pricing WS reconnected, re-subscribed")
                return True
            except Exception:
                logger.debug("Pricing WS reconnect attempt %d failed", attempt + 1)
        return False

    async def __aenter__(self) -> PricingWebSocket:
        try:
            await self._connect()
        except Exception as exc:
            url = self._config.pricing_ws_url
            raise WebSocketError(f"Failed to connect to {url}: {exc}") from exc
        return self

    async def __aexit__(self, *args: Any) -> None:
        self._closed = True
        if self._ws:
            await self._ws.close()
            self._ws = None

    def __aiter__(self) -> AsyncIterator[PriceTick]:
        return self

    async def __anext__(self) -> PriceTick:
        if self._closed:
            raise StopAsyncIteration
        while True:
            if self._ws is None:
                raise WebSocketError("WebSocket not connected")
            try:
                raw = await self._ws.recv()
                data = json.loads(raw)
                return PriceTick.model_validate(data)
            except websockets.exceptions.ConnectionClosed:
                if self._closed:
                    raise StopAsyncIteration
                logger.debug("Pricing WS disconnected, attempting reconnect")
                reconnected = await self._reconnect()
                if not reconnected:
                    raise StopAsyncIteration
