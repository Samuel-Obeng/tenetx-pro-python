"""Example: full RFQ (Request For Quote) workflow."""

import asyncio
import os
from decimal import Decimal

from tenetx import QuoteStatus, RFQAction, TenetXConfig
from tenetx.ws.rfq import RFQWebSocket

config = TenetXConfig(
    email=os.environ["TENETX_EMAIL"],
    password=os.environ["TENETX_PASSWORD"],
    rest_base_url=os.environ["TENETX_REST_URL"],
    rfq_ws_url=os.environ["TENETX_RFQ_WS_URL"],
)


async def main() -> None:
    async with RFQWebSocket(config) as rfq:
        # Get server time
        server_time = await rfq.get_server_time()
        print(f"Server time: {server_time}ms")

        # Request a quote to buy 0.1 BTC
        quote = await rfq.request_quote(
            base="BTC",
            counterpart="USD",
            action=RFQAction.BUY_BASE,
            quantity=Decimal("0.1"),
            custom_ref="my-quote-001",
        )
        print(f"Quote status: {quote.status}, price: {quote.price}")

        if quote.status == QuoteStatus.OPEN and quote.quoteRef:
            # Execute the trade
            trade = await rfq.execute_trade(quote.quoteRef, custom_ref="my-trade-001")
            print(f"Trade status: {trade.status}")
            print(f"  Price: {trade.price}")
            print(f"  Quantity: {trade.quantity}")
            print(f"  Total: {trade.totalAmount}")
        elif quote.status == QuoteStatus.REJECTED:
            print(f"Quote rejected: {quote.reason}")


if __name__ == "__main__":
    asyncio.run(main())
