"""Example: streaming real-time prices via WebSocket."""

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


async def main() -> None:
    async with PricingWebSocket(config, user_id="YOUR_USER_ID", pairs=["BTC/USD", "ETH/USD"]) as ws:
        async for tick in ws:
            print(f"{tick.symbol}: bid={tick.bid}, ask={tick.ask}")


if __name__ == "__main__":
    asyncio.run(main())
