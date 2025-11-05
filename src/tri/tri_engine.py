import os
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Quote:
    bid: float
    ask: float
    bid_size: float = 0.0
    ask_size: float = 0.0


@dataclass(frozen=True)
class TriSignal:
    direction: str
    edge: float
    forward_edge: float
    reverse_edge: float


class TriEngine:
    def __init__(self, fee: float, min_edge: float, ttl_ms: int = 1200):
        self.fee = fee
        self.min_edge = min_edge
        self.ttl = ttl_ms / 1000.0

        # slippage + volume guards
        self.min_book_ratio = float(os.getenv("TRI_MIN_BOOK_RATIO", "2"))   # book >= 2× trade size
        self.max_slippage = float(os.getenv("TRI_MAX_SLIPPAGE", "0.001"))   # 0.1%

    def _gross_forward(self, q_ab: Quote, q_bc: Quote, q_ac: Quote) -> float:
        f = 1.0 - self.fee
        return (1.0 / q_ab.ask) * f * (1.0 / q_bc.ask) * f * (q_ac.bid * f)

    def _gross_reverse(self, q_ab: Quote, q_bc: Quote, q_ac: Quote) -> float:
        f = 1.0 - self.fee
        return (1.0 / q_ac.ask) * f * (q_bc.bid * f) * (q_ab.bid * f)

    def _slippage_check(self, q: Quote) -> bool:
        mid = (q.bid + q.ask) / 2.0
        spread = (q.ask - q.bid) / mid
        return spread <= self.max_slippage

    def _volume_check(self, q: Quote, size: float) -> bool:
        return (q.bid_size >= size * self.min_book_ratio) and (q.ask_size >= size * self.min_book_ratio)

    def evaluate(self, quotes: Dict[str, Quote]) -> Optional[TriSignal]:
        for side in ("AB", "BC", "AC"):
            if side not in quotes:
                return None

        q_ab, q_bc, q_ac = quotes["AB"], quotes["BC"], quotes["AC"]

        # 0-value guard
        if min(q_ab.bid, q_ab.ask, q_bc.bid, q_bc.ask, q_ac.bid, q_ac.ask) <= 0:
            return None

        # slippage guard
        if not (self._slippage_check(q_ab) and self._slippage_check(q_bc) and self._slippage_check(q_ac)):
            if os.getenv("DEBUG", "0") == "1":
                print("[REJECT] slippage")
            return None

        # depth guard
        notional = float(os.getenv("TRI_NOTIONAL_A", "50"))
        if not (self._volume_check(q_ab, notional) and 
                self._volume_check(q_bc, notional) and 
                self._volume_check(q_ac, notional)):
            if os.getenv("DEBUG", "0") == "1":
                print("[REJECT] volume")
            return None

        gross_forward = self._gross_forward(q_ab, q_bc, q_ac)
        fwd = gross_forward - 1.0

        gross_reverse = self._gross_reverse(q_ab, q_bc, q_ac)
        rev = gross_reverse - 1.0

        edge = max(fwd, rev)
        direction = "AB->BC->CA" if fwd >= rev else "AC->CB->BA"

        dbg = os.getenv("DEBUG", "0") == "1"
        if dbg:
            print(f"[EDGE] fwd={fwd:.8f} rev={rev:.8f} pick={edge:.8f} dir={direction}")

        force = os.getenv("TRI_FORCE", "0") == "1"
        if not force and edge < self.min_edge:
            if dbg:
                print(f"[NOEDGE] edge={edge:.8f}")
            return None

        return TriSignal(direction, edge, fwd, rev)
