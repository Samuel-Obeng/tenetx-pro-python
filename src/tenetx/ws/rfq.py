"""RFQ (Request For Quote) WebSocket client with state tracking."""

from __future__ import annotations

import asyncio
import json
import logging
from decimal import Decimal
from typing import Any

import websockets
import websockets.asyncio.client

from tenetx.auth import AuthManager
from tenetx.config import TenetXConfig
from tenetx.enums import QuoteStatus, RFQAction
from tenetx.exceptions import OrderError, WebSocketError
from tenetx.models.ws import QuoteRef, QuoteResponse, TradeResponse

logger = logging.getLogger("tenetx.ws")


class RFQWebSocket:
    """Async context manager for RFQ trading with quote state tracking.

    Tracks open quotes and prevents trades against stale/closed quotes.

    Usage::

        async with RFQWebSocket(config) as rfq:
            quote = await rfq.request_quote(
                "BTC", "USD", RFQAction.BUY_BASE, Decimal("0.1")
            )
            if quote.status == QuoteStatus.OPEN:
                trade = await rfq.execute_trade(quote.quoteRef)
    """

    def __init__(self, config: TenetXConfig) -> None:
        self._config = config
        self._auth = AuthManager(config.email, config.password)
        self._ws: websockets.asyncio.client.ClientConnection | None = None
        self._open_quotes: dict[str, QuoteResponse] = {}
        self._closed = False

    async def _connect(self) -> None:
        url = self._config.rfq_ws_url
        if url is None:
            raise ValueError(
                "rfq_ws_url is required to use RFQWebSocket"
            )
        self._ws = await websockets.asyncio.client.connect(url)

    async def _reconnect(self) -> bool:
        """Attempt reconnection with exponential backoff."""
        max_retries = self._config.ws_max_retries
        base_delay = self._config.ws_base_delay
        for attempt in range(max_retries):
            delay = base_delay * (2 ** attempt)
            logger.debug(
                "RFQ WS reconnect attempt %d/%d in %.1fs",
                attempt + 1, max_retries, delay,
            )
            await asyncio.sleep(delay)
            try:
                await self._connect()
                logger.debug("RFQ WS reconnected")
                return True
            except Exception:
                logger.debug("RFQ WS reconnect attempt %d failed", attempt + 1)
        return False

    async def __aenter__(self) -> RFQWebSocket:
        try:
            await self._connect()
        except Exception as exc:
            url = self._config.rfq_ws_url
            raise WebSocketError(f"Failed to connect to {url}: {exc}") from exc
        return self

    async def __aexit__(self, *args: Any) -> None:
        self._closed = True
        self._open_quotes.clear()
        if self._ws:
            await self._ws.close()
            self._ws = None

    async def _send(self, msg: dict[str, Any]) -> None:
        if self._ws is None:
            raise WebSocketError("WebSocket not connected")
        await self._ws.send(json.dumps(msg))

    async def _recv(self) -> dict[str, Any]:
        if self._ws is None:
            raise WebSocketError("WebSocket not connected")
        raw = await self._ws.recv()
        result: dict[str, Any] = json.loads(raw)
        return result

    def _track_quote(self, quote: QuoteResponse) -> None:
        """Track or untrack a quote based on its status."""
        if quote.quoteRef is None:
            return
        qid = quote.quoteRef.id
        if quote.status == QuoteStatus.OPEN:
            self._open_quotes[qid] = quote
        else:
            self._open_quotes.pop(qid, None)

    def _validate_quote_ref(self, quote_ref: QuoteRef) -> None:
        """Ensure the quote is still tracked as open."""
        tracked = self._open_quotes.get(quote_ref.id)
        if tracked is None:
            raise OrderError(
                f"Quote {quote_ref.id} is not open (closed, expired, or unknown)",
                api_order_id=quote_ref.id,
            )
        if tracked.quoteRef and tracked.quoteRef.version != quote_ref.version:
            raise OrderError(
                f"Quote version mismatch: expected {tracked.quoteRef.version}, "
                f"got {quote_ref.version}",
                api_order_id=quote_ref.id,
            )

    async def get_server_time(self) -> int:
        """Request server time. Returns epoch milliseconds."""
        await self._send({"messageType": "TIME_REQUEST"})
        data = await self._recv()
        time_ms: int = data["timeMs"]
        return time_ms

    async def request_quote(
        self,
        base: str,
        counterpart: str,
        action: RFQAction,
        quantity: Decimal,
        custom_ref: str | None = None,
    ) -> QuoteResponse:
        """Send a QUOTE_REQUEST and wait for the QUOTE_RESPONSE."""
        token, timestamp = self._auth.generate_rest_token()
        msg: dict[str, Any] = {
            "messageType": "QUOTE_REQUEST",
            "pair": {"base": base, "counterpart": counterpart},
            "counterpartyAction": action.value,
            "quantity": float(quantity),
            "token": token,
            "tokenTimestamp": timestamp,
        }
        if custom_ref is not None:
            msg["customRef"] = custom_ref
        await self._send(msg)
        data = await self._recv()
        quote = QuoteResponse.model_validate(data)
        self._track_quote(quote)
        return quote

    async def execute_trade(
        self,
        quote_ref: QuoteRef,
        custom_ref: str | None = None,
    ) -> TradeResponse:
        """Send a TRADE_REQUEST against an open quote.

        Raises OrderError if the quote is not tracked as open or
        if the version doesn't match.
        """
        self._validate_quote_ref(quote_ref)
        msg: dict[str, Any] = {
            "messageType": "TRADE_REQUEST",
            "responseQuoteRef": quote_ref.model_dump(),
        }
        if custom_ref is not None:
            msg["customRef"] = custom_ref
        await self._send(msg)
        data = await self._recv()
        trade = TradeResponse.model_validate(data)
        # Quote is consumed after trade attempt
        self._open_quotes.pop(quote_ref.id, None)
        return trade

    async def close_quote(
        self,
        quote_ref: QuoteRef,
        custom_ref: str | None = None,
    ) -> dict[str, Any]:
        """Send a QUOTE_CLOSE_REQUEST to close an open quote."""
        self._validate_quote_ref(quote_ref)
        msg: dict[str, Any] = {
            "messageType": "QUOTE_CLOSE_REQUEST",
            "responseQuoteRef": quote_ref.model_dump(),
        }
        if custom_ref is not None:
            msg["customRef"] = custom_ref
        await self._send(msg)
        self._open_quotes.pop(quote_ref.id, None)
        return await self._recv()
