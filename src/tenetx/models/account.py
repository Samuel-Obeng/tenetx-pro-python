"""Account balance models."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class BalanceEntry(BaseModel):
    code: str
    available: Decimal
    locked: Decimal


class AccountBalances(BaseModel):
    card: list[BalanceEntry] = []
    mbi: list[BalanceEntry] = []
    wallet: list[BalanceEntry] = []
