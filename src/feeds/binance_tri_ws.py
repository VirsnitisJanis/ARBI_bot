# src/feeds/binance_tri_ws.py

import asyncio
import json
import os

import websockets


class BinanceTriWS:
    def __init__(self, bus, streams):
        self.bus = bus

        # normalize streams (btcUsdt -> btcusdt@bookTicker)
        self.streams = [
            s.lower().replace("@bookticker", "") + "@bookTicker"
            for s in streams
        ]

        # build correct Binance multi-stream URL
        self.url = (
            "wss://stream.binance.com:9443/stream?streams="
            + "/".join(self.streams)
        )

        if os.getenv("DEBUG") == "1":
            print("[WS-URL]", self.url)

    async def start(self):
        while True:
            try:
                async with websockets.connect(
                    self.url,
                    ping_interval=20,
                    ping_timeout=20,
                    max_size=None,
                ) as ws:
                    if os.getenv("DEBUG") == "1":
                        print("[WS] Connected to Binance")

                    async for msg in ws:
                        try:
                            data = json.loads(msg)
                            d = data.get("data")
                            if not d:
                                continue

                            sym = d.get("s")      # "BTCUSDT"
                            bid = float(d.get("b"))
                            ask = float(d.get("a"))

                            # feed bus
                            await self.bus.update(sym, bid, ask)

                            if os.getenv("DEBUG") == "Price":
                                print(f"[BIN] {sym} {bid} {ask}")

                        except Exception:
                            # malformed book tick message or missing fields
                            continue

            except Exception as e:
                if os.getenv("DEBUG") == "1":
                    print("[WS] Reconnect error:", e)
                await asyncio.sleep(1)
                continue
