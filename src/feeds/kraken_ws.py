import asyncio
import json
import os

import websockets

from core.price_bus import PriceBus


class KrakenWS:
    def __init__(self, bus: PriceBus):
        self.bus = bus
        self.symbol = os.getenv("SYMBOL_KRAKEN", "XBT/USDT")

    async def start(self):
        url = "wss://ws.kraken.com/"
        subscription = {
            "event": "subscribe",
            "pair": [self.symbol],
            "subscription": {"name": "ticker"},
        }
        while True:
            try:
                async with websockets.connect(url) as ws:
                    await ws.send(json.dumps(subscription))
                    async for raw in ws:
                        msg = json.loads(raw)
                        if isinstance(msg, list) and len(msg) > 1 and isinstance(msg[1], dict):
                            payload = msg[1]
                            if "b" in payload and "a" in payload:
                                bid = float(payload["b"][0])
                                ask = float(payload["a"][0])
                                if bid > 0 and ask > 0:
                                    await self.bus.update("kraken", bid, ask)
            except Exception:
                await asyncio.sleep(1)
