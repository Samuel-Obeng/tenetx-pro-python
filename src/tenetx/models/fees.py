"""Fee schedule models."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class FeeSchedule(BaseModel):
    id: int
    title: str
    fee_type_id: int | None = None
    sell_fix: Decimal | None = None
    sell_rate: Decimal | None = None
    sell_min_amt: Decimal | None = None
    sell_per_token: Decimal | None = None
    sell_value: Decimal | None = None
    buy_fix: Decimal | None = None
    buy_rate: Decimal | None = None
    buy_min_amt: Decimal | None = None
    buy_per_token: Decimal | None = None
    buy_value: Decimal | None = None
