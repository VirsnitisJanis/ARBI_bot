import asyncio
import time


class PriceBus:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._prices = {}

    async def update(self, venue, bid, ask):
        async with self._lock:
            self._prices[venue] = {"bid": bid, "ask": ask, "ts": time.time()}

    async def snapshot(self):
        async with self._lock:
            return {venue: data.copy() for venue, data in self._prices.items()}
