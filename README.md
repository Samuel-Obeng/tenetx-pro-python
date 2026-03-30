# TenetX Python SDK

Python SDK for the [SH Digital Assets (TenetX)](https://shdigital.io/tenetx-pro/) trading API. Provides synchronous and asynchronous HTTP clients, real-time price streaming via WebSocket, and an RFQ (Request For Quote) trading interface.

## Requirements

- Python 3.10+
- Dependencies: `httpx`, `pydantic` v2, `websockets`

## Installation

```bash
pip install tenetx
```

Or install from source:

```bash
git clone https://github.com/your-org/tenetx-pro-python.git
cd tenetx-pro-python
pip install .
```

## Quick Start

### 1. Set up your environment

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

`.env` contents:

```bash
TENETX_EMAIL=your-email@example.com
TENETX_PASSWORD=your-password
TENETX_REST_URL=https://bo.tenetx.xyz/mob
TENETX_PRICING_WS_URL=wss://ws.tenetx.xyz/ws
TENETX_RFQ_WS_URL=wss://rfq.tenetx.xyz/v1
```

> The SDK does **not** read `.env` files itself — it's a library. Your application is responsible for loading environment variables (e.g. with [`python-dotenv`](https://pypi.org/project/python-dotenv/)).

### 2. Create a config and client

```python
import os
from tenetx import TenetXClient, TenetXConfig

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
)

with TenetXClient(config) as client:
    info = client.ping()
    print("Server time:", info["serverTime"])

    balances = client.get_balances()
    for entry in balances.card:
        print(f"{entry.code}: {entry.available} available")
```

---

## Configuration

`TenetXConfig` is an immutable dataclass. The three required fields are `email`, `password`, and `rest_base_url`. WebSocket URLs are only needed if you use the WebSocket clients.

| Field | Type | Default | Description |
|---|---|---|---|
| `email` | `str` | *required* | Account email |
| `password` | `str` | *required* | Account password |
| `rest_base_url` | `str` | *required* | REST API base URL |
| `pricing_ws_url` | `str \| None` | `None` | Pricing WebSocket URL (required for `PricingWebSocket`) |
| `rfq_ws_url` | `str \| None` | `None` | RFQ WebSocket URL (required for `RFQWebSocket`) |
| `recv_window` | `int` | `5000` | Receive window in milliseconds |
| `timeout` | `float` | `30.0` | HTTP request timeout in seconds |
| `max_retries` | `int` | `3` | Max retries for GET requests |
| `retry_base_delay` | `float` | `0.5` | Base delay (seconds) for exponential backoff |
| `ws_max_retries` | `int` | `5` | Max WebSocket reconnection attempts |
| `ws_base_delay` | `float` | `1.0` | Base delay (seconds) for WebSocket reconnection backoff |

---

## REST API Client

The SDK provides two HTTP clients with identical interfaces:

- **`TenetXClient`** — synchronous (uses `httpx.Client`)
- **`AsyncTenetXClient`** — asynchronous (uses `httpx.AsyncClient`)

Both support context managers for automatic resource cleanup.

### Server

```python
# Synchronous
with TenetXClient(config) as client:
    server_info = client.ping()
    print(server_info["serverTime"])

# Asynchronous
async with AsyncTenetXClient(config) as client:
    server_info = await client.ping()
```

### Account

```python
balances = client.get_balances()

# AccountBalances has three lists: card, mbi, wallet
for entry in balances.card:
    print(f"{entry.code}: {entry.available} available, {entry.locked} locked")
```

### User Profile

```python
# Get profile
profile = client.get_profile()
print(profile.email, profile.first_name)

# Update profile
updated = client.update_profile(first_name="Alice", last_name="Smith")

# Notifications (paginated)
notifications, page_info = client.get_notifications(page=1)
for n in notifications:
    print(f"{n.subject}: {n.message}")
```

### Market Data

```python
# All currencies
currencies = client.get_currencies()
for c in currencies:
    print(f"{c.code}: bid={c.bid}, ask={c.ask}")

# All tickers
tickers = client.get_tickers()

# Single ticker
btc = client.get_ticker("BTC/USD")
print(f"BTC/USD: bid={btc.bid}, ask={btc.ask}")
```

### Orders

```python
from decimal import Decimal
from tenetx import OrderSide, OrderType

# Place a limit buy order
result = client.place_order(
    symbol="BTC/USD",
    side=OrderSide.BUY,
    order_type=OrderType.LIMIT,
    price=Decimal("40000"),
    amount=Decimal("0.01"),  # 0.01 BTC
)

# Place a market order using quote currency amount
result = client.place_order(
    symbol="BTC/USD",
    side=OrderSide.BUY,
    order_type=OrderType.MARKET,
    price=Decimal("43000"),
    contra_amount=Decimal("500"),  # $500 worth of BTC
)

# Get open orders
open_orders = client.get_open_orders()

# Cancel an order
resp = client.cancel_order(api_order_id="order-123")
print(resp.status)

# Check order status
order = client.get_order_status(api_order_id="order-123")

# Modify an order
client.modify_order(
    api_order_id="order-123",
    symbol="BTC/USD",
    side=OrderSide.BUY,
    order_type=OrderType.LIMIT,
    amount=Decimal("0.02"),
    price=Decimal("39500"),
)

# Order history with filters (paginated)
history, page_info = client.get_order_history(
    status_id="3,9",  # canceled + executed
    symbol="BTC/USD",
    page=1,
)
```

> **Note:** `amount` and `contra_amount` are mutually exclusive — supply exactly one.

### Fees

```python
fees = client.get_fees()
for f in fees:
    print(f"{f.title}: buy_rate={f.buy_rate}, sell_rate={f.sell_rate}")
```

---

## WebSocket Clients

### Real-Time Price Streaming

Stream live bid/ask prices with automatic reconnection and re-subscription.

```python
import asyncio
import os
from tenetx import TenetXConfig
from tenetx.ws.pricing import PricingWebSocket

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
    pricing_ws_url=os.environ["TENETX_PRICING_WS_URL"],
)

async def stream():
    async with PricingWebSocket(config, user_id="your-user-id", pairs=["BTC/USD", "ETH/USD"]) as ws:
        async for tick in ws:
            print(f"{tick.symbol}: bid={tick.bid}, ask={tick.ask}")

asyncio.run(stream())
```

`PricingWebSocket` is an async context manager and async iterator. On disconnection it automatically reconnects with exponential backoff and re-subscribes to the configured pairs.

### RFQ (Request For Quote) Trading

The RFQ client provides a quote-then-trade workflow with built-in safety: it tracks open quotes in memory and prevents trades against stale, expired, or closed quotes.

```python
import asyncio
import os
from decimal import Decimal
from tenetx import TenetXConfig, RFQAction, QuoteStatus
from tenetx.ws.rfq import RFQWebSocket

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
    rfq_ws_url=os.environ["TENETX_RFQ_WS_URL"],
)

async def trade():
    async with RFQWebSocket(config) as rfq:
        # Request a quote
        quote = await rfq.request_quote(
            base="BTC",
            counterpart="USD",
            action=RFQAction.BUY_BASE,
            quantity=Decimal("0.1"),
            custom_ref="my-quote-001",
        )
        print(f"Quote: {quote.status}, price={quote.price}")

        # Execute if open
        if quote.status == QuoteStatus.OPEN and quote.quoteRef:
            trade = await rfq.execute_trade(quote.quoteRef, custom_ref="my-trade-001")
            print(f"Trade: {trade.status}, price={trade.price}, total={trade.totalAmount}")

        # Or close the quote without trading
        # await rfq.close_quote(quote.quoteRef)

asyncio.run(trade())
```

#### RFQ Actions

| Action | Description |
|---|---|
| `RFQAction.BUY_BASE` | Buy base currency (e.g. buy BTC in BTC/USD) |
| `RFQAction.SELL_BASE` | Sell base currency |
| `RFQAction.BUY_COUNTERPART` | Buy counterpart currency |
| `RFQAction.SELL_COUNTERPART` | Sell counterpart currency |

---

## Enums

| Enum | Values |
|---|---|
| `OrderSide` | `BUY`, `SELL` |
| `OrderType` | `LIMIT`, `MARKET` |
| `OrderStatus` | `NEW` (0), `OPEN` (2), `CANCELED` (3), `EXECUTED` (9) |
| `RFQAction` | `BUY_BASE`, `SELL_BASE`, `BUY_COUNTERPART`, `SELL_COUNTERPART` |
| `QuoteStatus` | `OPEN`, `REJECTED`, `CLOSED` |
| `TradeStatus` | `FILLED`, `REJECTED` |

---

## Data Models

All monetary fields use `Decimal` for precision. Models are Pydantic v2 `BaseModel` subclasses.

### Account

- **`AccountBalances`** — contains `card`, `mbi`, and `wallet` lists of `BalanceEntry`
- **`BalanceEntry`** — `code: str`, `available: Decimal`, `locked: Decimal`

### Market

- **`Currency`** — `id`, `code`, `title`, `bid`, `ask`
- **`Ticker`** — `symbol`, `bid`, `ask`, `precision`, `minTradeAmount`, and more

### Orders

- **`Order`** — full order details including `apiOrderId`, `symbol`, `side`, `type`, `amount`, `price`, `status_id`, `exec_amount`, `exec_price`, `fill_fees`, timestamps
- **`CancelOrderResponse`** — `success`, `apiOrderId`, `status`
- **`PlaceOrderRequest`** — request model with validation (exactly one of `amount`/`contraAmount`)

### User

- **`UserProfile`** — account details (email, name, address, etc.)
- **`Notification`** — `subject`, `message`, `created`

### Fees

- **`FeeSchedule`** — `id`, `title`, buy/sell rates, minimums, and fixed fees

### WebSocket

- **`PriceTick`** — `symbol`, `bid`, `ask`
- **`QuoteRef`** — `id`, `version` (used to reference and validate quotes)
- **`QuoteResponse`** — `status`, `price`, `quoteRef`, `reason`
- **`TradeResponse`** — `status`, `price`, `quantity`, `totalAmount`, `tradeRef`
- **`CurrencyPair`** — `base`, `counterpart`

### Pagination

- **`PaginationInfo`** — `count` (total), `rows` (current page), `limit` (per page)

Returned as the second element of a tuple from paginated methods (`get_notifications`, `get_order_history`).

---

## Exceptions

All exceptions inherit from `TenetXError`.

| Exception | When |
|---|---|
| `TenetXError` | Base class for all SDK errors |
| `AuthenticationError` | Invalid credentials or expired token |
| `APIError` | API returns an error response. Has `code` and `response_body` attributes |
| `OrderError` | Order-related failures (stale quote, version mismatch). Has `api_order_id` attribute |
| `WebSocketError` | WebSocket connection or protocol errors |

```python
from tenetx import TenetXError, APIError, OrderError

try:
    client.place_order(...)
except OrderError as e:
    print(f"Order failed: {e}, order_id={e.api_order_id}")
except APIError as e:
    print(f"API error {e.code}: {e}")
except TenetXError as e:
    print(f"SDK error: {e}")
```

---

## Authentication

Authentication is handled automatically by the SDK. The flow is:

1. On initialization, `md5(password)` is computed and cached
2. On the first authenticated request, the client calls `/ping` to sync the local clock with the server
3. For each request, a token is generated: `md5(email:md5(password):timestamp)`
4. The `token` and `timestamp` are sent as query parameters

You never need to manage tokens manually.

---

## Retry & Reconnection Behavior

### HTTP Retries
- **GET requests** are retried up to `max_retries` times with exponential backoff
- **POST requests** are never retried (mutations are not idempotent — this prevents double-ordering)

### WebSocket Reconnection
- On disconnect, the client automatically reconnects with exponential backoff (`ws_base_delay * 2^attempt`)
- `PricingWebSocket` re-subscribes to all pairs after reconnecting
- `RFQWebSocket` clears stale quote tracking after reconnecting (open quotes from the previous session cannot be traded)
- Iteration stops if max retries are exhausted

---

## Examples

Complete working examples are in the [`examples/`](examples/) directory:

| File | Description |
|---|---|
| [`basic_usage.py`](examples/basic_usage.py) | Ping, currencies, tickers, balances |
| [`place_order.py`](examples/place_order.py) | Place, cancel, modify orders and view history |
| [`stream_prices.py`](examples/stream_prices.py) | Real-time price streaming via WebSocket |
| [`rfq_workflow.py`](examples/rfq_workflow.py) | Full RFQ quote-and-trade workflow |

---

## License

MIT
