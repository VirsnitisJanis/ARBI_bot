import asyncio
import json
import os
from typing import Iterable, Tuple

import httpx
import websockets

from tri.tri_price_bus import TriPriceBus


class KucoinTriWS:
    def __init__(self, bus: TriPriceBus, stream_symbols: Iterable[str]):
        self.bus = bus
        self.stream_symbols: Tuple[str, ...] = tuple(stream_symbols)

    async def _token(self):
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.kucoin.com/api/v1/bullet-public", timeout=10.0
            )
            response.raise_for_status()
            data = response.json()["data"]
            return data["token"], data["instanceServers"][0]["endpoint"]

    async def start(self):
        while True:
            try:
                token, endpoint = await self._token()
                url = f"{endpoint}?token={token}"
                async with websockets.connect(url, ping_interval=20, ping_timeout=20) as ws:
                    for symbol in self.stream_symbols:
                        await ws.send(
                            json.dumps(
                                {
                                    "id": symbol,
                                    "type": "subscribe",
                                    "topic": f"/market/ticker:{symbol}",
                                }
                            )
                        )
                    async for raw in ws:
                        message = json.loads(raw)
                        if message.get("type") != "message":
                            continue
                        topic = message.get("topic", "")
                        if "/market/ticker:" not in topic:
                            continue
                        symbol = topic.split(":", 1)[1]
                        norm = symbol.replace("-", "")
                        data = message.get("data") or {}
                        bid = float(data.get("bestBid") or 0)
                        ask = float(data.get("bestAsk") or 0)
                        if bid > 0 and ask > 0:
                            await self.bus.update(norm, bid, ask)
                            if os.getenv("DEBUG") == "1":
                                print(f"[KUC] {norm} bid={bid} ask={ask}")
            except Exception:
                await asyncio.sleep(1)
