import asyncio
import json

import websockets


class BinanceTriWebSocket:
    def __init__(self, sym_a, sym_b, sym_c, handler):
        self.sym_a = sym_a.lower()
        self.sym_b = sym_b.lower()
        self.sym_c = sym_c.lower()
        self.handler = handler

    async def run(self):
        stream = f"{self.sym_a}@bookTicker/{self.sym_b}@bookTicker/{self.sym_c}@bookTicker"
        url = f"wss://stream.binance.com:9443/stream?streams={stream}"

        async with websockets.connect(url) as ws:
            while True:
                msg = await ws.recv()
                data = json.loads(msg)
                await self.handler(data["data"])
