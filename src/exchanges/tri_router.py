import os
import time
from typing import Dict

import ccxt

from core.tri_symbols import TriSymbolSet


class TriRouter:
    def __init__(self, venue: str):
        self.venue = venue.lower()
        self.dry_run = os.getenv("DRY_RUN", "1") == "1"
        self.client = None if self.dry_run else self._build_client()

    def _build_client(self):
        cfg: Dict[str, str] = {}
        if self.venue == "binance":
            cls = ccxt.binance
            cfg.update(
                apiKey=os.getenv("BINANCE_API_KEY", ""),
                secret=os.getenv("BINANCE_SECRET", ""),
            )
        elif self.venue == "kraken":
            cls = ccxt.kraken
            cfg.update(
                apiKey=os.getenv("KRAKEN_API_KEY", ""),
                secret=os.getenv("KRAKEN_SECRET", ""),
            )
        elif self.venue == "kucoin":
            cls = ccxt.kucoin
            cfg.update(
                apiKey=os.getenv("KUCOIN_API_KEY", ""),
                secret=os.getenv("KUCOIN_SECRET", ""),
                password=os.getenv("KUCOIN_PASSPHRASE", ""),
            )
        else:
            raise ValueError(f"Unsupported venue '{self.venue}' for triangular router")

        client = cls({k: v for k, v in cfg.items() if v})
        client.enableRateLimit = True
        return client

    def _now_ms(self):
        return int(time.time() * 1000)


    def execute(self, direction: str, symbols: TriSymbolSet, notional_a: float):
        # DRY summary
        if self.dry_run:
            return {
                "dry_run": True,
                "venue": self.venue,
                "direction": direction,
                "notional_a": notional_a,
                "symbols": {"AB": symbols.ab_ccxt, "BC": symbols.bc_ccxt, "AC": symbols.ac_ccxt},
            }

        if direction != "AB->BC->CA":
            raise NotImplementedError("Live execution supports forward direction only")

        if self.venue != "binance":
            raise NotImplementedError("Live execution wired for Binance only")

        x = self.client
        cooldown_ms = int(os.getenv("COOLDOWN_MS", "1500"))
        t0 = self._now_ms()

        markets = x.load_markets()

        def amt(sym, amount):
            return float(x.amount_to_precision(sym, amount))

        def free(asset):
            # faster than full fetch on some venues
            bal = x.fetch_free_balance()
            return float(bal.get(asset, 0.0))

        # Symbols: AB = B/A, BC = C/B, AC = C/A  (CCXT BASE/QUOTE)
        AB = symbols.ab_ccxt
        BC = symbols.bc_ccxt
        AC = symbols.ac_ccxt

        # Snapshot pre-cycle A balance for PnL
        quote_a = AB.split("/")[1]
        base_b = AB.split("/")[0]
        base_c = BC.split("/")[0]
        pre_a = free(quote_a)

        # --- Leg 1: A -> B on AB (market BUY with quote notional) ---
        # Binance supports quoteOrderQty for market buy
        r1 = x.create_order(AB, "market", "buy", None, params={"quoteOrderQty": notional_a})
        o1 = x.fetch_order(r1["id"], AB)
        # Wait until closed (simple poll)
        for _ in range(12):
            if o1.get("status") == "closed":
                break
            x.sleep(100)
            o1 = x.fetch_order(r1["id"], AB)
        if o1.get("status") != "closed":
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg1_wait_close_timeout"}
        got_b = float(o1.get("filled") or 0.0)
        if got_b <= 0:
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg1_no_fill"}

        # --- Leg 2: B -> C on BC (market BUY spending B as quote) ---
        spend_b = min(free(base_b), got_b) * 0.999
        if spend_b <= 0:
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg2_no_balance_B"}
        r2 = x.create_order(BC, "market", "buy", None, params={"quoteOrderQty": spend_b})
        o2 = x.fetch_order(r2["id"], BC)
        # Wait until closed (simple poll)
        for _ in range(12):
            if o2.get("status") == "closed":
                break
            x.sleep(100)
            o2 = x.fetch_order(r2["id"], BC)
        if o2.get("status") != "closed":
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg2_wait_close_timeout"}
        got_c = float(o2.get("filled") or 0.0)
        if got_c <= 0:
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg2_no_fill"}

        # --- Leg 3: C -> A on AC (market SELL amount = C) ---
        sell_c = min(free(base_c), got_c) * 0.999
        if sell_c <= 0:
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg3_no_balance_C"}
        sell_c = amt(AC, sell_c)
        r3 = x.create_order(AC, "market", "sell", sell_c)
        o3 = x.fetch_order(r3["id"], AC)
        # Wait until closed (simple poll)
        for _ in range(12):
            if o3.get("status") == "closed":
                break
            x.sleep(100)
            o3 = x.fetch_order(r3["id"], AC)
        if o3.get("status") != "closed":
            x.sleep(cooldown_ms)
            return {"ok": False, "stage": "leg3_wait_close_timeout"}

        # PnL in A
        post_a = free(quote_a)
        pnl_a = post_a - pre_a
        elapsed = self._now_ms() - t0
        x.sleep(cooldown_ms)
        return {"ok": True, "venue": self.venue, "ms": elapsed, "pnl_A": pnl_a}
