import asyncio
import json

import websockets


class BinanceUSDCTriWS:
    """
    Minimal USDC triangular bookTicker WS feed
    Piemēram: USDC/USDT + BTC/USDC + ETH/BTC vai USDC/BTC + BTC/ETH + ETH/USDC
    """

    BASE = "wss://stream.binance.com:9443/stream?streams="

    def __init__(self, s_ab, s_bc, s_ac, on_quote):
        # Symbols like BTCUSDC -> btcusdc@bookTicker
        self.stream_ab = f"{s_ab.lower()}@bookTicker"
        self.stream_bc = f"{s_bc.lower()}@bookTicker"
        self.stream_ac = f"{s_ac.lower()}@bookTicker"
        self.url = self.BASE + "/".join([self.stream_ab, self.stream_bc, self.stream_ac])
        self.on_quote = on_quote

    async def run(self):
        async with websockets.connect(self.url) as ws:
            while True:
                msg = await ws.recv()
                data = json.loads(msg)
                tick = data.get("data", {})
                sym = tick.get("s", "").upper()
                
                # parse prices
                bid = float(tick.get("b", 0))
                ask = float(tick.get("a", 0))

                # send to callback
                await self.on_quote(sym, bid, ask)
