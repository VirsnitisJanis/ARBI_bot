import asyncio
import json

import websockets
from tri.tri_price_bus import TriPriceBus


class BinanceTriWS:
    def __init__(self, bus: TriPriceBus, streams):
        self.bus = bus
        self.streams = streams
        self.url = "wss://stream.binance.com:9443/stream"

    async def start(self):
        stream_param = "/stream?streams=" + "/".join(s.lower() + "@bookTicker" for s in self.streams)
        url = self.url + stream_param

        async for ws in websockets.connect(url):
            try:
                async for msg in ws:
                    data = json.loads(msg)
                    if "data" not in data:
                        continue
                    d = data["data"]
                    sym = d["s"]  # symbol like BTCUSDT
                    bid = float(d.get("b", 0))
                    ask = float(d.get("a", 0))
                    if bid > 0 and ask > 0:
                        await self.bus.update(sym, bid, ask)
                        if __debug__:
                            print(f"[BIN] {sym} bid={bid} ask={ask}")
            except:
                await asyncio.sleep(0.2)
                continue
