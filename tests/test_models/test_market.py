"""Tests for market data models."""

from decimal import Decimal

from tenetx.models.market import Currency, Ticker


def test_currency_from_api():
    data = {"id": 1, "code": "BTC", "title": "Bitcoin", "bid": 43541.38, "ask": 43805.51}
    c = Currency.model_validate(data)
    assert c.code == "BTC"
    assert isinstance(c.bid, Decimal)


def test_ticker_from_api():
    data = {
        "symbol": "BTC/USD",
        "token": "BTC",
        "currency": "USD",
        "bid": 43541.38,
        "ask": 43805.51,
        "feesId": 2,
        "precision": 8,
        "minTradeAmount": 0.001,
    }
    t = Ticker.model_validate(data)
    assert t.symbol == "BTC/USD"
    assert t.minTradeAmount == Decimal("0.001")


def test_ticker_minimal():
    data = {"symbol": "BTC/USD", "bid": 43000, "ask": 43100}
    t = Ticker.model_validate(data)
    assert t.token is None
    assert t.feesId is None
