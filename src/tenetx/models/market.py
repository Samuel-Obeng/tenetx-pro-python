"""Market data models."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class Currency(BaseModel):
    id: int
    code: str
    title: str
    bid: Decimal
    ask: Decimal


class Ticker(BaseModel):
    symbol: str
    token: str | None = None
    currency: str | None = None
    bid: Decimal
    ask: Decimal
    feesId: int | None = None
    precision: int | None = None
    minTradeAmount: Decimal | None = None
