"""Tests for account models."""

from decimal import Decimal

from tenetx.models.account import AccountBalances, BalanceEntry


def test_balance_entry_decimal_coercion():
    entry = BalanceEntry(code="BTC", available=0.003, locked=0)
    assert isinstance(entry.available, Decimal)
    assert entry.code == "BTC"


def test_account_balances_from_api_response():
    data = {
        "card": [
            {"code": "ETH", "available": 0, "locked": 0},
            {"code": "BTC", "available": 0.003, "locked": 0},
            {"code": "USD", "available": 8958.76, "locked": 0},
        ],
        "mbi": [
            {"code": "USD", "available": 1000, "locked": 20},
        ],
        "wallet": [
            {"code": "BTC", "available": 0, "locked": 0},
        ],
    }
    balances = AccountBalances.model_validate(data)
    assert len(balances.card) == 3
    assert len(balances.mbi) == 1
    assert len(balances.wallet) == 1
    assert balances.card[1].code == "BTC"
    assert balances.mbi[0].locked == Decimal("20")


def test_account_balances_empty():
    balances = AccountBalances()
    assert balances.card == []
    assert balances.mbi == []
    assert balances.wallet == []
