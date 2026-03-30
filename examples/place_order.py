"""Example: placing and managing orders."""

import os
from decimal import Decimal

from tenetx import OrderSide, OrderType, TenetXClient, TenetXConfig

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
)

with TenetXClient(config) as client:
    # Place a limit buy order
    result = client.place_order(
        symbol="BTC/USD",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        price=Decimal("40000"),
        amount=Decimal("0.01"),
    )
    print("Order placed:", result)

    # Place an order using contra amount (quote currency amount)
    result = client.place_order(
        symbol="BTC/USD",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        price=Decimal("43000"),
        contra_amount=Decimal("500"),  # Buy $500 worth of BTC
    )
    print("Contra amount order:", result)

    # Check open orders
    open_orders = client.get_open_orders()
    for order in open_orders:
        print(f"  {order.apiOrderId}: {order.side} {order.amount} @ {order.price}")

    # Cancel an order
    if open_orders:
        cancel_resp = client.cancel_order(open_orders[0].apiOrderId or "")
        print("Cancelled:", cancel_resp.status)

    # Get order history (executed and canceled)
    history, page_info = client.get_order_history(status_id="3,9")
    print(f"History: {len(history)} orders")
