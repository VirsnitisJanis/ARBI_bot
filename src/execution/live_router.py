import os

import ccxt


class LiveRouter:
    def __init__(self, venue):
        if venue == "binance":
            self.ex = ccxt.binance({
                "apiKey": os.getenv("BINANCE_API_KEY",""),
                "secret": os.getenv("BINANCE_SECRET","")
            })
        elif venue == "kucoin":
            self.ex = ccxt.kucoin({
                "apiKey": os.getenv("KUCOIN_API_KEY",""),
                "secret": os.getenv("KUCOIN_SECRET",""),
                "password": os.getenv("KUCOIN_PASSPHRASE","")
            })
        elif venue == "kraken":
            self.ex = ccxt.kraken({
                "apiKey": os.getenv("KRAKEN_API_KEY",""),
                "secret": os.getenv("KRAKEN_SECRET","")
            })
        else:
            raise ValueError("unknown venue")

    async def order(self, symbol, side, amount, price):
        return self.ex.create_order(symbol, "market", side, amount)

