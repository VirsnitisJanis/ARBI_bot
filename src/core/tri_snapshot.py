import time

from tri.tri_price_bus import TriPriceBus


class TriLiveSnapshot:
    """
    Pulls 3-leg snapshot from TriPriceBus and ensures data freshness & completeness.
    """

    def __init__(self, bus: TriPriceBus, ttl=1.5):
        # Max seconds allowed since last price update
        self.bus = bus
        self.ttl = ttl

    async def snapshot(self, syms):
        """
        syms example:
        {
            "AB": "BTCUSDT",
            "BC": "ETHBTC",
            "AC": "ETHUSDT"
        }
        Returns {
            "valid": True/False,
            "missing": [...],
            "legs": {
                "AB": {bid, ask, ts},
                ...
            }
        }
        """

        book = self.bus.book
        now = time.time()

        missing = []
        legs = {}

        for leg, sym in syms.items():
            if sym not in book:
                missing.append(leg)
                continue

            data = book[sym]
            age = now - data["ts"]

            if age > self.ttl:
                missing.append(leg)
                continue

            legs[leg] = data

        if missing:
            return {
                "valid": False,
                "missing": missing,
                "legs": None
            }

        return {
            "valid": True,
            "missing": [],
            "legs": legs
        }
