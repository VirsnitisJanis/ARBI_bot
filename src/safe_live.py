# src/safe_live.py

import asyncio
import os
import time
from typing import Dict, Optional

import ccxt.async_support as ccxt_async

# --- Project deps (keeps your existing architecture if present) ---
try:
    from core.tri_symbols_ext import mk_tri_symbols_any
except Exception:
    # minimal shim if project helper is missing
    from dataclasses import dataclass
    @dataclass
    class _Syms:
        ab_ccxt: str
        bc_ccxt: str
        ac_ccxt: str
        ab_stream: str
        bc_stream: str
        ac_stream: str
        a: str
        b: str
        c: str
    def mk_tri_symbols_any(venue: str, a: str, b: str, c: str):
        # ccxt symbols
        ab = f"{b}/{a}"   # AB leg: quote in A
        ac = f"{c}/{a}"
        bc = f"{c}/{b}"
        # WS bookTicker stream ids for Binance-style; safe default for others
        def stream(sym: str):
            s = sym.replace("/", "").lower()
            return f"{s}@bookTicker"
        return _Syms(
            ab_ccxt=ab.replace("/", ""),
            bc_ccxt=bc.replace("/", ""),
            ac_ccxt=ac.replace("/", ""),
            ab_stream=stream(f"{b}{a}"),
            bc_stream=stream(f"{c}{b}"),
            ac_stream=stream(f"{c}{a}"),
            a=a.upper(), b=b.upper(), c=c.upper(),
        )

# Execution stack (present in your repo)
try:
    from execution.live_router import LiveRouter
    HAVE_LIVE_ROUTER = True
except Exception:
    HAVE_LIVE_ROUTER = False

try:
    from execution.safety import Safety
except Exception:
    class Safety:
        def __init__(self): pass
        def can_trade(self) -> bool: return True

try:
    from execution.slippage_guard import SlippageGuard
except Exception:
    class SlippageGuard:
        def __init__(self, bps: float): self.bps = bps
        async def allow(self, symbol_ccxt: str, side: str, amount: float, price: float) -> bool:
            return True

# Our inventory helpers (you added these earlier)
from execution.inventory import (apply_fill_estimate, choose_first_leg,
                                 ensure_cycle_capacity, load_balances)

# Optional (if you have a price bus + engine)
HAVE_ENGINE = True
try:
    from core.tri_engine import TriEngine
    from core.tri_price_bus import TriPriceBus
except Exception:
    HAVE_ENGINE = False

# ccxt fallback
import ccxt


def env(name: str, default: Optional[str] = None) -> str:
    v = os.getenv(name, default)
    if v is None:
        raise RuntimeError(f"Missing env: {name}")
    return v


async def fetch_wallet_ccxt(venue: str, key: str, secret: str, password: Optional[str] = None) -> Dict[str, float]:
    ex_map = {
        "binance": ccxt_async.binance,
        "kucoin": ccxt_async.kucoin,
        "kraken": ccxt_async.kraken,
    }
    if venue not in ex_map:
        raise RuntimeError(f"Unsupported venue '{venue}' for async ccxt balance fetch")

    kwargs = {"apiKey": key, "secret": secret, "enableRateLimit": True}
    if venue == "kucoin" and password:
        kwargs["password"] = password

    ex = ex_map[venue](kwargs)

    try:
        bal = await ex.fetch_balance()
        wallet = bal.get("total") or bal.get("free") or {}

        return {
            "USDC": float(wallet.get("USDC", 0) or 0),
            "BTC": float(wallet.get("BTC", 0) or 0),
            "ETH": float(wallet.get("ETH", 0) or 0),
        }
    except Exception as e:
        print(f"[BAL-ERR] {e}")
        return {"USDC": 0, "BTC": 0, "ETH": 0}
    finally:
        await ex.close()





async def pull_quotes_ccxt(venue: str, syms) -> Dict[str, Dict[str, float]]:
    """Fallback if TriPriceBus/WS not available."""
    if venue != "binance":
        raise RuntimeError("CCXT fallback quotes only implemented for binance in this file")

    ex = ccxt.binance({"enableRateLimit": True})

    def t(sym: str):
        # expects ccxt format like 'BTC/USDC', we kept syms.*_ccxt in raw (no slash)
        if sym == syms.ab_ccxt:
            base, quote = syms.b, syms.a
        elif sym == syms.ac_ccxt:
            base, quote = syms.c, syms.a
        else:
            base, quote = syms.c, syms.b
        return f"{base}/{quote}"

    ab = ex.fetch_ticker(t(syms.ab_ccxt))
    ac = ex.fetch_ticker(t(syms.ac_ccxt))
    bc = ex.fetch_ticker(t(syms.bc_ccxt))

    def mk(x):
        bid = float(x["bid"]) if x.get("bid") else float(x["last"])
        ask = float(x["ask"]) if x.get("ask") else float(x["last"])
        return {"bid": bid, "ask": ask}

    return {"AB": mk(ab), "AC": mk(ac), "BC": mk(bc)}


async def main():
    venue = env("TRI_EXCHANGE").lower()

    # Select assets
    if venue == "binance":
        a = env("BINANCE_A")
        b = env("BINANCE_B")
        c = env("BINANCE_C")
    elif venue == "kucoin":
        a = env("KUCOIN_A")
        b = env("KUCOIN_B")
        c = env("KUCOIN_C")
    elif venue == "kraken":
        a = env("KRAKEN_A")
        b = env("KRAKEN_B")
        c = env("KRAKEN_C")
    else:
        raise RuntimeError(f"Unsupported TRI_EXCHANGE: {venue}")

    syms = mk_tri_symbols_any(venue, a, b, c)

    # Config
    dry = os.getenv("DRY_RUN", "1") == "1"
    size_a = float(env("TRI_NOTIONAL_A", "10"))
    min_edge = float(env("TRI_MIN_EDGE", "0.001"))
    taker_fee = float(env("TRI_FEE_TAKER", "0.0006"))
    debug = os.getenv("DEBUG", "0") == "1"
    depth_limit = int(os.getenv("ORDERBOOK_LIMIT", "10"))
    order_slip_bps = float(env("ORDER_SLIPPAGE_BPS", "25"))
    force_ccxt = os.getenv("FORCE_CCXT", "0") == "1"

    # Services
    exe = LiveRouter(venue) if HAVE_LIVE_ROUTER else None
    safety = Safety()
    slip = SlippageGuard(venue, order_slip_bps, depth_limit)

    print(f"[BOOT] venue={venue} AB={syms.ab_ccxt} BC={syms.bc_ccxt} AC={syms.ac_ccxt}")

    # --- PRICE FEED MODE ---
    engine = None
    bus = None

    if not force_ccxt and HAVE_ENGINE:
        try:
            bus = TriPriceBus(venue, syms)
            engine = TriEngine(min_edge=min_edge, fee=taker_fee)
            print(f"[WS-URL] {bus.ws_url()}")
            await bus.connect()
            if debug:
                print(f"[WS] Connected to {venue} engine")
        except Exception as e:
            print(f"[WS-FAIL] {e}")
            engine = None
            bus = None

    if force_ccxt or engine is None:
        print("[WS] CCXT polling mode enabled")
        engine = None
        bus = None

    # Wallet API
    key = os.getenv(f"{venue.upper()}_KEY") or os.getenv(f"{venue.upper()}_API_KEY")
    secret = os.getenv(f"{venue.upper()}_SECRET")
    password = os.getenv(f"{venue.upper()}_PASS") or os.getenv(f"{venue.upper()}_PASSPHRASE")

    if not key or not secret:
        raise RuntimeError(f"Missing API credentials for {venue}")

    # === LOOP ===
    while True:
        try:
            wallet = await fetch_wallet_ccxt(venue, key, secret, password)
        except Exception as e:
            if debug: print(f"[BAL-ERR] {e}")
            wallet = {}

        abc = load_balances(wallet, syms)
        bal_a = wallet.get(syms.a, 0)
        bal_b = wallet.get(syms.b, 0)
        bal_c = wallet.get(syms.c, 0)

        print(f"[BAL] {syms.a}={bal_a:.8f} {syms.b}={bal_b:.8f} {syms.c}={bal_c:.8f}")


        # quotes
        if engine:
            quotes = await bus.snapshot()
        else:
            quotes = await pull_quotes_ccxt(venue, syms)
            print("[QUOTE]", quotes)


        # simple edge calc
        ab_ask = float(quotes["AB"]["ask"])
        bc_ask = float(quotes["BC"]["ask"])
        ac_bid = float(quotes["AC"]["bid"])
        out_a = (1 / ab_ask) / bc_ask * ac_bid
        edge = out_a - 1

        if edge < min_edge:
            await asyncio.sleep(0.01)
            continue

        first_leg, side = choose_first_leg("AB->BC->CA")
        price = ab_ask
        symbol_ccxt = syms.ab_ccxt

        ok_cap, reason = ensure_cycle_capacity(abc, "AB->BC->CA", size_a, price)
        if not ok_cap:
            if debug: print(f"[REJECT] vol {reason}")
            continue

        if not await slip.allow(symbol_ccxt, side, size_a, price):
            if debug: print(f"[REJECT] slippage {symbol_ccxt}")
            continue

        # execute / simulate
        if dry or exe is None:
            filled = size_a / price
            fill_price = price
        else:
            fill = await exe.order(symbol_ccxt, side, size_a, price)
            filled = float(fill.get("filled", size_a))
            fill_price = float(fill.get("price", price))

        apply_fill_estimate(abc,"AB->BC->CA", side, first_leg, size_a, fill_price, taker_fee)

        if debug: print(f"[FILL] {symbol_ccxt} {side} {size_a} @ {fill_price} edge={edge:.5f}")

        await asyncio.sleep(0.02)




if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
