"""Basic usage of the TenetX SDK."""

import os

from tenetx import TenetXClient, TenetXConfig

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
)

with TenetXClient(config) as client:
    # Public endpoint - no auth needed
    server_info = client.ping()
    print("Server time:", server_info["serverTime"])

    # Get currencies
    currencies = client.get_currencies()
    for c in currencies:
        print(f"{c.code}: bid={c.bid}, ask={c.ask}")

    # Get tickers
    tickers = client.get_tickers()
    for t in tickers:
        print(f"{t.symbol}: bid={t.bid}, ask={t.ask}")

    # Get balances
    balances = client.get_balances()
    for entry in balances.card:
        print(f"Card {entry.code}: {entry.available} available, {entry.locked} locked")
