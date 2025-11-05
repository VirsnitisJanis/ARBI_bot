import os, time, math
from dotenv import load_dotenv
load_dotenv(".env")

import ccxt
from core.tri_symbols import mk_tri_symbols
from tri.tri_engine import TriEngine, Quote

venue = os.getenv("TRI_EXCHANGE","binance").lower()
A = os.getenv("TRI_A","USDT").upper()
B = os.getenv("TRI_B","BTC").upper()
C = os.getenv("TRI_C","ETH").upper()
fee = float(os.getenv("TRI_FEE_TAKER","0.0006"))
min_edge = float(os.getenv("TRI_MIN_EDGE","0.0010"))

symbols = mk_tri_symbols(venue, A, B, C)

print("✅ Symbols:", symbols)

x = ccxt.binance()
markets = x.load_markets()

pairs = [symbols.ab_ccxt, symbols.bc_ccxt, symbols.ac_ccxt]
for p in pairs:
    if p not in markets:
        raise Exception(f"❌ Market missing: {p}")
print("✅ All markets exist")

# Fetch orderbooks
books = {p: x.fetch_order_book(p) for p in pairs}

def best(q):
    return Quote(bid=q["bids"][0][0], ask=q["asks"][0][0])

quotes = {
    "AB": best(books[symbols.ab_ccxt]),
    "BC": best(books[symbols.bc_ccxt]),
    "AC": best(books[symbols.ac_ccxt])
}

print("✅ Live quotes fetched")

engine = TriEngine(fee_taker=fee, min_edge=min_edge)
signal = engine.evaluate(quotes)

print("📊 Computed edges:", {
    "forward": signal.forward_edge if signal else None,
    "reverse": signal.reverse_edge if signal else None
})

if signal and signal.edge > 0:
    print("✅ Opportunity detected:", signal)
else:
    print("ℹ️ No profitable edge right now (normal)")

print("✅ SELF-TEST PASS")
