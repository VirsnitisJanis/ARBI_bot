import time
from typing import Dict, Iterable


class TriRisk:
    def __init__(self, ttl_ms: int):
        self.ttl_s = ttl_ms / 1000.0

    def ready(self, snapshot: Dict[str, Dict[str, float]], required_symbols: Iterable[str]) -> bool:
        now = time.time()
        for symbol in required_symbols:
            quote = snapshot.get(symbol)
            if not quote:
                return False
            ts = quote.get("ts", 0.0)
            if now - ts > self.ttl_s:
                return False
            bid = float(quote.get("bid", 0.0))
            ask = float(quote.get("ask", 0.0))
            if bid <= 0 or ask <= 0:
                return False
        return True
