"""WebSocket message models."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from tenetx.enums import QuoteStatus, RFQAction, TradeStatus


class PriceTick(BaseModel):
    symbol: str
    bid: Decimal
    ask: Decimal


class CurrencyPair(BaseModel):
    base: str
    counterpart: str


class QuoteRef(BaseModel):
    id: str
    version: int


class QuoteRequest(BaseModel):
    messageType: str = "QUOTE_REQUEST"
    customRef: str | None = None
    pair: CurrencyPair
    counterpartyAction: RFQAction
    quantity: Decimal
    token: str
    tokenTimestamp: int


class QuoteResponse(BaseModel):
    messageType: str = "QUOTE_RESPONSE"
    quoteRef: QuoteRef | None = None
    status: QuoteStatus | None = None
    reason: str | None = None
    price: Decimal | None = None
    request: dict[str, Any] | None = None


class TradeResponse(BaseModel):
    messageType: str = "TRADE_RESPONSE"
    tradeRef: str | None = None
    tradeTime: int | None = None
    status: TradeStatus | None = None
    reason: str | None = None
    quoteResponse: dict[str, Any] | None = None
    quantity: Decimal | None = None
    price: Decimal | None = None
    totalAmount: Decimal | None = None
