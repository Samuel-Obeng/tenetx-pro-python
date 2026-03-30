"""TenetX SDK enumerations."""

from __future__ import annotations

from enum import Enum, IntEnum


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, Enum):
    LIMIT = "limit"
    MARKET = "market"


class OrderStatus(IntEnum):
    NEW = 0
    OPEN = 2
    CANCELED = 3
    EXECUTED = 9


class RFQAction(str, Enum):
    BUY_BASE = "BUY_BASE"
    SELL_BASE = "SELL_BASE"
    BUY_COUNTERPART = "BUY_COUNTERPART"
    SELL_COUNTERPART = "SELL_COUNTERPART"


class QuoteStatus(str, Enum):
    OPEN = "OPEN"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"


class TradeStatus(str, Enum):
    FILLED = "FILLED"
    REJECTED = "REJECTED"
