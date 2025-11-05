import asyncio
import os

from core.tri_snapshot import TriLiveSnapshot
from core.tri_symbols_ext import mk_tri_symbols_any
from execution.fill_sim import FillSim
from execution.live_router import LiveRouter
from execution.safety import Safety
from feeds.binance_tri_ws import BinanceTriWS
from feeds.kraken_tri_ws import KrakenTriWS
from feeds.kucoin_tri_rest import KucoinTriREST
from feeds.kucoin_tri_ws import KucoinTriWS
from tri.tri_engine import Quote, TriEngine
from tri.tri_price_bus import TriPriceBus


async def _select_feed(venue, bus, streams):
    if venue == "binance":
        return BinanceTriWS(bus, streams)
    elif venue == "kucoin":
        ws = KucoinTriWS(bus, streams)
        rest = KucoinTriREST(bus, streams)
        asyncio.create_task(rest.start())
        return ws
    elif venue == "kraken":
        return KrakenTriWS(bus, streams)
    raise ValueError(venue)


async def main():
    venue = os.getenv("TRI_EXCHANGE")
    a = os.getenv(f"{venue.upper()}_A")
    b = os.getenv(f"{venue.upper()}_B")
    c = os.getenv(f"{venue.upper()}_C")

    syms = mk_tri_symbols_any(venue, a, b, c)
    streams = (syms.ab_stream, syms.bc_stream, syms.ac_stream)

    print(f"[BOOT] venue={venue} AB={syms.ab_stream} BC={syms.bc_stream} AC={syms.ac_stream}")

    bus = TriPriceBus()
    snapshot = TriLiveSnapshot(bus, ttl=1.5)
    engine = TriEngine(
        fee=float(os.getenv("TRI_FEE_TAKER", "0.0006")),
        min_edge=float(os.getenv("TRI_MIN_EDGE", "0.001")),
        ttl_ms=int(os.getenv("TRI_TTL_MS", "1200")),
    )

    safety = Safety(int(os.getenv("COOLDOWN_MS", "1500")))
    exe = FillSim() if os.getenv("DRY_RUN","1") == "1" else LiveRouter(venue)

    feed = await _select_feed(venue, bus, streams)
    asyncio.create_task(feed.start())

    size = float(os.getenv("TRI_NOTIONAL_A","50"))

    while True:
        snap = await snapshot.snapshot({
            "AB": syms.ab_stream,
            "BC": syms.bc_stream,
            "AC": syms.ac_stream
        })

        if not snap["valid"]:
            await asyncio.sleep(0.002)
            continue

        legs = snap["legs"]

        quotes = {
            k: Quote(bid=v["bid"], ask=v["ask"])
            for k, v in legs.items()
        }

        sig = engine.evaluate(quotes)
        if not sig:
            await asyncio.sleep(0.0005)
            continue

        if not safety.can_trade():
            continue
        safety.mark()

        px = legs["AC"]["ask"]
        side = "buy"

        fill = await exe.execute({
            "symbol": syms.ac_ccxt,
            "side": side,
            "amount": size,
            "price": px
        })

        print("[SIM-FILL]", fill)
        await asyncio.sleep(0.001)


if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
