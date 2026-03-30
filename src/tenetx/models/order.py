"""Order models."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, model_validator

from tenetx.enums import OrderSide, OrderType


class PlaceOrderRequest(BaseModel):
    symbol: str
    side: OrderSide
    type: OrderType
    price: Decimal
    amount: Decimal | None = None
    contraAmount: Decimal | None = None

    @model_validator(mode="after")
    def _check_amount_xor_contra(self) -> PlaceOrderRequest:
        if self.amount is not None and self.contraAmount is not None:
            raise ValueError("Specify amount OR contraAmount, not both")
        if self.amount is None and self.contraAmount is None:
            raise ValueError("One of amount or contraAmount is required")
        return self


class Order(BaseModel):
    apiOrderId: str | None = None
    order_id: str | None = None
    symbol: str | None = None
    side: str | None = None
    type: str | None = None
    amount: Decimal | None = None
    price: Decimal | None = None
    status_id: int | None = None
    exec_amount: Decimal | None = None
    exec_price: Decimal | None = None
    fill_fees: Decimal | None = None
    commission: Decimal | None = None
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    created: str | None = None
    modified: str | None = None


class CancelOrderResponse(BaseModel):
    success: int
    apiOrderId: str
    status: str
