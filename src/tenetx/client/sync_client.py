"""Synchronous TenetX HTTP client."""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import httpx

from tenetx.auth import AuthManager
from tenetx.client._base import (
    build_auth_params,
    check_response,
    sleep_retry,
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


class TenetXClient:
    """Synchronous client for the TenetX REST API."""

    def __init__(self, config: TenetXConfig) -> None:
        self._config = config
        self._auth = AuthManager(config.email, config.password)
        self._http = httpx.Client(
            base_url=config.rest_base_url,
            timeout=config.timeout,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> TenetXClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _ensure_clock_synced(self) -> None:
        """Sync clock on first authenticated request."""
        if not self._auth.clock_synced:
            try:
                data = self.ping()
                server_time: int = data.get("serverTime", 0)
                if server_time:
                    self._auth.sync_clock(server_time)
                    logger.debug("Clock synced, offset=%d", server_time)
            except Exception:
                logger.debug("Clock sync failed, using local time")

    def _auth_params(self) -> dict[str, Any]:
        self._ensure_clock_synced()
        return build_auth_params(self._auth, self._config.recv_window)

    def _get(
        self, path: str, params: dict[str, Any] | None = None, *, auth: bool = True
    ) -> dict[str, Any]:
        p: dict[str, Any] = {}
        if auth:
            p.update(self._auth_params())
        if params:
            p.update(params)

        last_exc: Exception | None = None
        for attempt in range(self._config.max_retries + 1):
            try:
                resp = self._http.get(path, params=p)
                resp.raise_for_status()
                return check_response(resp.json())
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_exc = exc
                if attempt < self._config.max_retries:
                    logger.debug("GET %s retry %d/%d", path, attempt + 1, self._config.max_retries)
                    sleep_retry(attempt, self._config.retry_base_delay)
        raise last_exc  # type: ignore[misc]

    def _post(self, path: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """POST request — no retry (mutations are not idempotent)."""
        params = self._auth_params()
        resp = self._http.post(path, params=params, data=data or {})
        resp.raise_for_status()
        return check_response(resp.json())

    # --- Server ---

    def ping(self) -> dict[str, Any]:
        resp = self._http.get("/ping")
        resp.raise_for_status()
        return check_response(resp.json(), raw=True)

    # --- Account ---

    def get_balances(self) -> AccountBalances:
        data = self._get("/balance")
        return AccountBalances.model_validate(data["body"])

    # --- User ---

    def get_profile(self) -> UserProfile:
        data = self._get("/user/profile")
        return UserProfile.model_validate(data["body"])

    def update_profile(self, **fields: Any) -> UserProfile:
        data = self._post("/user/profile", data=fields)
        return UserProfile.model_validate(data["body"])

    def get_notifications(
        self, page: int = 1
    ) -> tuple[list[Notification], PaginationInfo | None]:
        data = self._get("/user/notify", params={"page": page})
        items = [Notification.model_validate(n) for n in data.get("body", [])]
        page_info = (
            PaginationInfo.model_validate(data["page"]) if "page" in data else None
        )
        return items, page_info

    # --- Market Data ---

    def get_currencies(self) -> list[Currency]:
        data = self._get("/currency")
        return [Currency.model_validate(c) for c in data["body"]]

    def get_tickers(self) -> list[Ticker]:
        data = self._get("/tickers")
        return [Ticker.model_validate(t) for t in data["body"]]

    def get_ticker(self, symbol: str) -> Ticker:
        data = self._get("/ticker", params={"symbol": symbol})
        return Ticker.model_validate(data["body"])

    # --- Orders ---

    def place_order(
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
        return self._post("/order", data=payload)

    def cancel_order(self, api_order_id: str) -> CancelOrderResponse:
        data = self._get("/cancelOrder", params={"apiOrderId": api_order_id})
        return CancelOrderResponse.model_validate(data)

    def get_order_status(self, api_order_id: str) -> Order:
        data = self._get("/orderStatus", params={"apiOrderId": api_order_id})
        return Order.model_validate(data)

    def modify_order(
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
        return self._post("/modifyOrder", data=payload)

    def get_open_orders(self) -> list[Order]:
        data = self._get("/openOrders")
        return [Order.model_validate(o) for o in data["body"]]

    def get_order_history(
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
        data = self._get("/historyOrders", params=params)
        orders = [Order.model_validate(o) for o in data["body"]]
        page_info = (
            PaginationInfo.model_validate(data["page"]) if "page" in data else None
        )
        return orders, page_info

    # --- Fees ---

    def get_fees(self) -> list[FeeSchedule]:
        data = self._get("/fees")
        return [FeeSchedule.model_validate(f) for f in data["body"]]
