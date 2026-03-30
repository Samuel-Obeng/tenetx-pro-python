"""Tests for order models."""

from decimal import Decimal

import pytest

from tenetx.enums import OrderSide, OrderType
from tenetx.models.order import CancelOrderResponse, Order, PlaceOrderRequest


def test_place_order_with_amount():
    req = PlaceOrderRequest(
        symbol="BTC/USD",
        side=OrderSide.BUY,
        type=OrderType.LIMIT,
        price=Decimal("43000"),
        amount=Decimal("0.1"),
    )
    assert req.amount == Decimal("0.1")
    assert req.contraAmount is None


def test_place_order_with_contra_amount():
    req = PlaceOrderRequest(
        symbol="BTC/USD",
        side=OrderSide.BUY,
        type=OrderType.MARKET,
        price=Decimal("43000"),
        contraAmount=Decimal("1000"),
    )
    assert req.contraAmount == Decimal("1000")
    assert req.amount is None


def test_place_order_both_amounts_raises():
    with pytest.raises(ValueError, match="not both"):
        PlaceOrderRequest(
            symbol="BTC/USD",
            side=OrderSide.BUY,
            type=OrderType.LIMIT,
            price=Decimal("43000"),
            amount=Decimal("0.1"),
            contraAmount=Decimal("1000"),
        )


def test_place_order_no_amount_raises():
    with pytest.raises(ValueError, match="required"):
        PlaceOrderRequest(
            symbol="BTC/USD",
            side=OrderSide.BUY,
            type=OrderType.LIMIT,
            price=Decimal("43000"),
        )


def test_order_from_status_response():
    data = {
        "success": 1,
        "status_id": 0,
        "order_id": "",
        "apiOrderId": "rYhxgpwW7FXY",
        "side": "buy",
        "symbol": "ETHUSD",
        "price": 460,
        "amount": 0.02,
        "stop_loss": 0,
        "take_profit": 0,
        "exec_price": None,
        "exec_amount": None,
        "commission": 0,
        "type": "limit",
    }
    order = Order.model_validate(data)
    assert order.apiOrderId == "rYhxgpwW7FXY"
    assert order.price == Decimal("460")


def test_cancel_order_response():
    data = {"success": 1, "apiOrderId": "abc123", "status": "canceled"}
    resp = CancelOrderResponse.model_validate(data)
    assert resp.status == "canceled"
