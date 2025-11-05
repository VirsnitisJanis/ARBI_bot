import asyncio
import json
import os

import websockets

from core.price_bus import PriceBus


class BinanceWS:
    def __init__(self, bus: PriceBus):
        self.bus = bus
        symbol = os.getenv("SYMBOL_BINANCE", "btcusdt").lower()
        self.url = f"wss://stream.binance.com:9443/ws/{symbol}@bookTicker"

    async def start(self):
        while True:
            try:
                async with websockets.connect(self.url) as ws:
                    async for raw in ws:
                        msg = json.loads(raw)
                        bid = float(msg.get("b") or 0)
                        ask = float(msg.get("a") or 0)
                        if bid > 0 and ask > 0:
                            await self.bus.update("binance", bid, ask)
            except Exception:
                await asyncio.sleep(1)
