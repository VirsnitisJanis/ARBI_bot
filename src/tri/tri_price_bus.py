
import asyncio
import time


class TriPriceBus:
    """
    Central price bus for triangular arbitrage.
    Stores bid/ask data keyed by normalized symbol.
    """

    def __init__(self):
        # book = { "BTCUSDT": {"bid":..,"ask":..,"ts":..}, ... }
        self.book = {}
        self._lock = asyncio.Lock()

    async def update(self, symbol: str, bid: float, ask: float):
        sym = symbol.replace("/", "").replace("-", "").upper()
        ts = time.time()
        async with self._lock:
            self.book[sym] = {"bid": bid, "ask": ask, "ts": ts}


