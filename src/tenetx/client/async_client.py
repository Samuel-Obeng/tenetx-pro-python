"""Asynchronous TenetX HTTP client."""

from __future__ import annotations

import asyncio
import logging
from decimal import Decimal
from typing import Any

import httpx

from tenetx.auth import AuthManager
from tenetx.client._base import (
    build_auth_params,
    check_response,
    retry_delay,
    validate_order_amounts,
)
from tenetx.config import TenetXConfig
from tenetx.enums import OrderSide, OrderType
from tenetx.models.account import AccountBalances
from tenetx.models.common import PaginationInfo
from tenetx.models.fees import FeeSchedule
from tenetx.models.market import Currency, Ticker
from tenetx.models.order import CancelOrderResponse, Order
from tenetx.models.user import Notification, UserProfile

logger = logging.getLogger("tenetx")


class AsyncTenetXClient:
    """Asynchronous client for the TenetX REST API."""

    def __init__(self, config: TenetXConfig) -> None:
        self._config = config
        self._auth = AuthManager(config.email, config.password)
        self._http = httpx.AsyncClient(
            base_url=config.rest_base_url,
            timeout=config.timeout,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> AsyncTenetXClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def _ensure_clock_synced(self) -> None:
        """Sync clock on first authenticated request."""
        if not self._auth.clock_synced:
            try:
                data = await self.ping()
                server_time: int = data.get("serverTime", 0)
                if server_time:
                    self._auth.sync_clock(server_time)
                    logger.debug("Clock synced, offset=%d", server_time)
            except Exception:
                logger.debug("Clock sync failed, using local time")

    async def _auth_params(self) -> dict[str, Any]:
        await self._ensure_clock_synced()
        return build_auth_params(self._auth, self._config.recv_window)

    async def _get(
        self, path: str, params: dict[str, Any] | None = None, *, auth: bool = True
    ) -> dict[str, Any]:
        p: dict[str, Any] = {}
        if auth:
            p.update(await self._auth_params())
        if params:
            p.update(params)

        last_exc: Exception | None = None
        for attempt in range(self._config.max_retries + 1):
            try:
                resp = await self._http.get(path, params=p)
                resp.raise_for_status()
                return check_response(resp.json())
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_exc = exc
                if attempt < self._config.max_retries:
                    logger.debug(
                        "GET %s retry %d/%d", path, attempt + 1, self._config.max_retries
                    )
                    await asyncio.sleep(retry_delay(attempt, self._config.retry_base_delay))
        raise last_exc  # type: ignore[misc]

    async def _post(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """POST request — no retry (mutations are not idempotent)."""
        params = await self._auth_params()
        resp = await self._http.post(path, params=params, data=data or {})
        resp.raise_for_status()
        return check_response(resp.json())

    # --- Server ---

    async def ping(self) -> dict[str, Any]:
        resp = await self._http.get("/ping")
        resp.raise_for_status()
        return check_response(resp.json(), raw=True)

    # --- Account ---

    async def get_balances(self) -> AccountBalances:
        data = await self._get("/balance")
        return AccountBalances.model_validate(data["body"])

    # --- User ---

    async def get_profile(self) -> UserProfile:
        data = await self._get("/user/profile")
        return UserProfile.model_validate(data["body"])

    async def update_profile(self, **fields: Any) -> UserProfile:
        data = await self._post("/user/profile", data=fields)
        return UserProfile.model_validate(data["body"])

    async def get_notifications(
        self, page: int = 1
    ) -> tuple[list[Notification], PaginationInfo | None]:
        data = await self._get("/user/notify", params={"page": page})
        items = [Notification.model_validate(n) for n in data.get("body", [])]
        page_info = (
            PaginationInfo.model_validate(data["page"]) if "page" in data else None
        )
        return items, page_info

    # --- Market Data ---

    async def get_currencies(self) -> list[Currency]:
        data = await self._get("/currency")
        return [Currency.model_validate(c) for c in data["body"]]

    async def get_tickers(self) -> list[Ticker]:
        data = await self._get("/tickers")
        return [Ticker.model_validate(t) for t in data["body"]]

    async def get_ticker(self, symbol: str) -> Ticker:
        data = await self._get("/ticker", params={"symbol": symbol})
        return Ticker.model_validate(data["body"])

    # --- Orders ---

    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        price: Decimal,
        amount: Decimal | None = None,
        contra_amount: Decimal | None = None,
    ) -> dict[str, Any]:
        validate_order_amounts(amount, contra_amount)
        payload: dict[str, Any] = {
            "symbol": symbol,
            "side": side.value,
            "type": order_type.value,
            "price": str(price),
        }
        if amount is not None:
            payload["amount"] = str(amount)
        if contra_amount is not None:
            payload["contraAmount"] = str(contra_amount)
        return await self._post("/order", data=payload)

    async def cancel_order(self, api_order_id: str) -> CancelOrderResponse:
        data = await self._get("/cancelOrder", params={"apiOrderId": api_order_id})
        return CancelOrderResponse.model_validate(data)

    async def get_order_status(self, api_order_id: str) -> Order:
        data = await self._get("/orderStatus", params={"apiOrderId": api_order_id})
        return Order.model_validate(data)

    async def modify_order(
        self,
        api_order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        amount: Decimal,
        price: Decimal,
    ) -> dict[str, Any]:
        payload = {
            "apiOrderId": api_order_id,
            "symbol": symbol,
            "side": side.value,
            "type": order_type.value,
            "amount": str(amount),
            "price": str(price),
        }
        return await self._post("/modifyOrder", data=payload)

    async def get_open_orders(self) -> list[Order]:
        data = await self._get("/openOrders")
        return [Order.model_validate(o) for o in data["body"]]

    async def get_order_history(
        self,
        status_id: str | None = None,
        order_type: str | None = None,
        side: str | None = None,
        symbol: str | None = None,
        page: int = 1,
    ) -> tuple[list[Order], PaginationInfo | None]:
        params: dict[str, Any] = {"page": page}
        if status_id is not None:
            params["statusId"] = status_id
        if order_type is not None:
            params["type"] = order_type
        if side is not None:
            params["side"] = side
        if symbol is not None:
            params["symbol"] = symbol
        data = await self._get("/historyOrders", params=params)
        orders = [Order.model_validate(o) for o in data["body"]]
        page_info = (
            PaginationInfo.model_validate(data["page"]) if "page" in data else None
        )
        return orders, page_info

    # --- Fees ---

    async def get_fees(self) -> list[FeeSchedule]:
        data = await self._get("/fees")
        return [FeeSchedule.model_validate(f) for f in data["body"]]
