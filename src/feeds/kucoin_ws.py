import asyncio
import json
import os

import httpx
import websockets

from core.price_bus import PriceBus


class KucoinWS:
    def __init__(self, bus: PriceBus):
        self.bus = bus
        self.symbol = os.getenv("SYMBOL_KUCOIN", "BTC-USDT")

    async def _token(self):
        async with httpx.AsyncClient() as client:
            response = await client.post("https://api.kucoin.com/api/v1/bullet-public")
            response.raise_for_status()
            return response.json()["data"]["token"]

    async def start(self):
        while True:
            try:
                token = await self._token()
                url = f"wss://ws-api-spot.kucoin.com/?token={token}"
                async with websockets.connect(url) as ws:
                    subscription = {
                        "id": 1,
                        "type": "subscribe",
                        "topic": f"/market/ticker:{self.symbol}",
                    }
                    await ws.send(json.dumps(subscription))
                    async for raw in ws:
                        msg = json.loads(raw)
                        if "data" in msg:
                            data = msg["data"]
                            bid = float(data.get("bestBid") or 0)
                            ask = float(data.get("bestAsk") or 0)
                            if bid > 0 and ask > 0:
                                await self.bus.update("kucoin", bid, ask)
            except Exception:
                await asyncio.sleep(1)
