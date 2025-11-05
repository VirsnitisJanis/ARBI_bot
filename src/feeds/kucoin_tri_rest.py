import asyncio
import os

import ccxt

from tri.tri_price_bus import TriPriceBus


class KucoinTriREST:
    def __init__(self, bus: TriPriceBus, symbols):
        self.bus = bus
        self.ab, self.bc, self.ac = symbols
        self.ex = ccxt.kucoin()

    async def start(self):
        while True:
            try:
                for sym in (self.ab, self.bc, self.ac):
                    ticker = self.ex.fetch_ticker(sym.replace("-", "/"))
                    bid = float(ticker.get("bid") or 0)
                    ask = float(ticker.get("ask") or 0)
                    if bid > 0 and ask > 0:
                        norm = sym.replace("-", "")
                        await self.bus.update(norm, bid, ask)
                        if os.getenv("DEBUG") == "1":
                            print(f"[KUC-REST] {norm} bid={bid} ask={ask}")
                await asyncio.sleep(0.25)
            except Exception:
                await asyncio.sleep(0.5)
