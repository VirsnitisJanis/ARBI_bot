import os

import ccxt


def build_exchange(factory, **config):
    filtered = {k: v for k, v in config.items() if v}
    client = factory(filtered)
    client.enableRateLimit = True
    return client


class TraderREST:
    def __init__(self):
        self.dry_run = os.getenv("DRY_RUN", "1") == "1"
        self.clients = {
            "binance": build_exchange(
                ccxt.binance,
                apiKey=os.getenv("BINANCE_API_KEY", ""),
                secret=os.getenv("BINANCE_SECRET", ""),
            ),
            "kraken": build_exchange(
                ccxt.kraken,
                apiKey=os.getenv("KRAKEN_API_KEY", ""),
                secret=os.getenv("KRAKEN_SECRET", ""),
            ),
            "kucoin": build_exchange(
                ccxt.kucoin,
                apiKey=os.getenv("KUCOIN_API_KEY", ""),
                secret=os.getenv("KUCOIN_SECRET", ""),
                password=os.getenv("KUCOIN_PASSPHRASE", ""),
            ),
        }

    def market(self, venue, symbol, side, size):
        if self.dry_run:
            return {
                "dry_run": True,
                "venue": venue,
                "symbol": symbol,
                "side": side,
                "size": size,
            }
        client = self.clients[venue]
        return client.create_order(symbol, "market", side, size)
