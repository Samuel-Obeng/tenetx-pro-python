"""TenetX Python SDK for the SH Digital Assets trading API."""

from tenetx._version import __version__
from tenetx.auth import AuthManager
from tenetx.client.async_client import AsyncTenetXClient
from tenetx.client.sync_client import TenetXClient
from tenetx.config import TenetXConfig
from tenetx.enums import (
    OrderSide,
    OrderStatus,
    OrderType,
    QuoteStatus,
    RFQAction,
    TradeStatus,
)
from tenetx.exceptions import (
    APIError,
    AuthenticationError,
    OrderError,
    TenetXError,
    WebSocketError,
)
from tenetx.models import (
    AccountBalances,
    BalanceEntry,
    CancelOrderResponse,
    Currency,
    CurrencyPair,
    FeeSchedule,
    Notification,
    Order,
    PaginationInfo,
    PlaceOrderRequest,
    PriceTick,
    QuoteRef,
    QuoteRequest,
    QuoteResponse,
    Ticker,
    TradeResponse,
    UserProfile,
)
from tenetx.ws.pricing import PricingWebSocket
from tenetx.ws.rfq import RFQWebSocket

__all__ = [
    "__version__",
    # Auth
    "AuthManager",
    # Clients
    "AsyncTenetXClient",
    "TenetXClient",
    # Config
    "TenetXConfig",
    # Enums
    "OrderSide",
    "OrderStatus",
    "OrderType",
    "QuoteStatus",
    "RFQAction",
    "TradeStatus",
    # Exceptions
    "APIError",
    "AuthenticationError",
    "OrderError",
    "TenetXError",
    "WebSocketError",
    # Models
    "AccountBalances",
    "BalanceEntry",
    "CancelOrderResponse",
    "Currency",
    "CurrencyPair",
    "FeeSchedule",
    "Notification",
    "Order",
    "PaginationInfo",
    "PlaceOrderRequest",
    "PriceTick",
    "QuoteRef",
    "QuoteRequest",
    "QuoteResponse",
    "Ticker",
    "TradeResponse",
    "UserProfile",
    # WebSocket
    "PricingWebSocket",
    "RFQWebSocket",
]
