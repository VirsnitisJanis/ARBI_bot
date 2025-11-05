import asyncio
import json
import os
from typing import Iterable

import websockets

from tri.tri_price_bus import TriPriceBus


class KrakenTriWS:
    def __init__(self, bus: TriPriceBus, stream_pairs: Iterable[str]):
        self.bus = bus
        self.stream_pairs = tuple(stream_pairs)
        self.url = "wss://ws.kraken.com/"
        self.subscription = {
            "event": "subscribe",
            "subscription": {"name": "ticker"},
            "pair": list(self.stream_pairs),
        }

    async def start(self) -> None:
        while True:
            try:
                async with websockets.connect(self.url, ping_interval=20, ping_timeout=20) as ws:
                    await ws.send(json.dumps(self.subscription))
                    async for raw in ws:
                        message = json.loads(raw)
                        if isinstance(message, list) and len(message) > 1 and isinstance(message[1], dict):
                            payload = message[1]
                            if "b" not in payload or "a" not in payload:
                                continue
                            try:
                                bid = float(payload["b"][0])
                                ask = float(payload["a"][0])
                            except (ValueError, TypeError):
                                continue
                            pair = message[-1]
                            if isinstance(pair, str):
                                await self.bus.update(pair, bid, ask)
                                if os.getenv("DEBUG") == "1":
                                    print(f"[KRK] {pair} bid={bid} ask={ask}")
            except Exception:
                await asyncio.sleep(1)
