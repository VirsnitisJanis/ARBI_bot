import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class TriSignal:
    side: str
    symbol: str
    price: float
    edge: float


class TriEngine:
    """
    Compute triangular arbitrage signal from snapshot.
    """

    def __init__(self, fee: float, min_edge: float, ttl_ms: int = 1200):
        self.fee = fee
        self.min_edge = min_edge
        self.ttl = ttl_ms / 1000.0  # convert ms → seconds

    def try_signal(self, legs: dict):
        """
        legs = {
            "AB": {bid, ask, ts},
            "BC": {...},
            "AC": {...}
        }
        """

        # age check
        import time
        now = time.time()
        for leg in ("AB", "BC", "AC"):
            if now - legs[leg]["ts"] > self.ttl:
                return None

        # arbitrage math
        ab = legs["AB"]
        bc = legs["BC"]
        ac = legs["AC"]

        # A -> B -> C -> A loop
        buy_ab = 1 / ab["ask"]
        buy_bc = 1 / bc["ask"]
        sell_ac = ac["bid"]

        result = buy_ab * buy_bc * sell_ac
        edge = result - 1

        if edge <= self.min_edge + self.fee:
            return None

        class Sig:
            symbol = "ETHUSDT"
            side = "buy"
            price = ac["ask"]

        return Sig()
