import math
import os

import ccxt.async_support as ccxt


class SlippageGuard:
    def __init__(self, venue: str = None, max_bps: int = None, depth_limit: int = None):
        self.venue = (venue or os.getenv("TRI_EXCHANGE")).lower()
        self.max_bps = int(os.getenv("ORDER_SLIPPAGE_BPS", str(max_bps or 25)))
        self.depth_limit = int(os.getenv("ORDERBOOK_LIMIT", str(depth_limit or 10)))

        if not hasattr(ccxt, self.venue):
            raise ValueError(f"Unknown venue for slippage guard: {self.venue}")

        cls = getattr(ccxt, self.venue)
        self.client = cls({"enableRateLimit": True})

    async def _vwap(self, symbol_ccxt: str, side: str, amount: float, limit: int):
        orderbook = await self.client.fetch_order_book(symbol_ccxt, limit=limit)
        levels = orderbook["asks"] if side.lower() == "buy" else orderbook["bids"]

        need = amount
        cost = 0.0
        filled = 0.0

        for price, size in levels:
            take = min(need, size)
            cost += take * price
            filled += take
            need -= take
            if need <= 0:
                break

        if filled <= 0:
            return math.inf

        return cost / filled

    async def allow(self, symbol_ccxt: str, side: str, amount: float, ref_price: float) -> bool:
        try:
            vwap_price = await self._vwap(symbol_ccxt, side, amount, self.depth_limit)
            slip = (vwap_price - ref_price) / ref_price if side.lower() == "buy" else (ref_price - vwap_price) / ref_price
            slip_bps = slip * 10000
            return slip_bps <= self.max_bps
        except Exception as exc:
            if os.getenv("DEBUG") == "1":
                print(f"[SLIP-ERR] {self.venue} {symbol_ccxt}: {exc}")
            return False

    async def close(self):
        await self.client.close()
