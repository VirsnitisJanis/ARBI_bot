import time
from typing import Dict


class RiskGuard:
    def fresh(self, snapshot: Dict[str, dict], ttl: float = 3.0) -> bool:
        now = time.time()
        fresh_count = sum(1 for data in snapshot.values() if now - data.get("ts", 0) <= ttl)
        return fresh_count > 1
