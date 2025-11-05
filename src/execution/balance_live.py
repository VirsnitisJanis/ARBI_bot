import os

import ccxt.async_support as ccxt


class LiveBalance:
    def __init__(self, venue):
        self.venue = venue
        self.skip = os.getenv("SAFE_SKIP_BALANCE", "0") == "1"
        key = os.getenv(f"{venue.upper()}_KEY")
        secret = os.getenv(f"{venue.upper()}_SECRET")

        self.client = None
        if not self.skip and key and secret:
            cls = getattr(ccxt, venue)
            self.client = cls({
                "apiKey": key,
                "secret": secret,
                "enableRateLimit": True
            })

    async def fetch(self):
        if self.skip or not self.client:
            return {}
        try:
            bal = await self.client.fetch_balance()
            return bal.get("total", {})
        except ccxt.AuthenticationError as e:
            print(f"[BALANCE-ERR] auth {self.venue}: {e}")
            self.skip = True
            return {}
        except Exception as e:
            print(f"[BALANCE-ERR] {self.venue} {e}")
            return {}

    async def close(self):
        if self.client:
            await self.client.close()
