import asyncio
import json
import os
from typing import Dict

from dotenv import load_dotenv

from core.tri_symbols import mk_tri_symbols
from exchanges.tri_router import TriRouter
from feeds.binance_tri_ws import BinanceTriWS
from tri.tri_engine import Quote, TriEngine
from tri.tri_price_bus import TriPriceBus
from tri.tri_risk import TriRisk


def _quote_map(snapshot: Dict[str, Dict[str, float]], symbols) -> Dict[str, Quote]:
    return {
        "AB": Quote(bid=float(snapshot[symbols.ab_stream]["bid"]), ask=float(snapshot[symbols.ab_stream]["ask"])),
        "BC": Quote(bid=float(snapshot[symbols.bc_stream]["bid"]), ask=float(snapshot[symbols.bc_stream]["ask"])),
        "AC": Quote(bid=float(snapshot[symbols.ac_stream]["bid"]), ask=float(snapshot[symbols.ac_stream]["ask"])),
    }


async def tri_loop(bus: TriPriceBus, engine: TriEngine, risk: TriRisk, router: TriRouter, symbols, notional_a: float, log_json: bool):
    while True:
        snapshot = await bus.snapshot()
        required = (symbols.ab_stream, symbols.bc_stream, symbols.ac_stream)
        if not risk.ready(snapshot, required):
            await asyncio.sleep(0.05)
            continue

        quotes = _quote_map(snapshot, symbols)
        signal = engine.evaluate(quotes)
        if signal:
            if log_json:
                print(
                    json.dumps(
                        {
                            "tri_signal": {
                                "direction": signal.direction,
                                "edge": signal.edge,
                                "forward_edge": signal.forward_edge,
                                "reverse_edge": signal.reverse_edge,
                                "notional_a": notional_a,
                            }
                        }
                    )
                )
            else:
                print(
                    f"[TRI] dir={signal.direction} edge={signal.edge * 100:.3f}% "
                    f"fwd={signal.forward_edge * 100:.3f}% rev={signal.reverse_edge * 100:.3f}% "
                    f"stake={notional_a}"
                )
            outcome = router.execute(signal.direction, symbols, notional_a)
            if outcome and log_json:
                print(json.dumps({"tri_router": outcome}))
            elif outcome:
                print(f"[TRI-ROUTER] {outcome}")
        await asyncio.sleep(0.05)


async def main():
    load_dotenv()

    venue = os.getenv("TRI_EXCHANGE", "binance").lower()
    asset_a = os.getenv("TRI_A", "USDT").upper()
    asset_b = os.getenv("TRI_B", "BTC").upper()
    asset_c = os.getenv("TRI_C", "ETH").upper()

    fee = float(os.getenv("TRI_FEE_TAKER", "0.0006"))
    min_edge = float(os.getenv("TRI_MIN_EDGE", "0.0010"))
    notional_a = float(os.getenv("TRI_NOTIONAL_A", "50"))
    ttl_ms = int(os.getenv("TRI_TTL_MS", "1200"))
    log_json = os.getenv("TRI_LOG_JSON", "0") == "1"

    symbols = mk_tri_symbols(venue, asset_a, asset_b, asset_c)
    bus = TriPriceBus(ttl=max(2.0, ttl_ms / 1000.0))
    engine = TriEngine(fee_taker=fee, min_edge=min_edge)
    risk = TriRisk(ttl_ms=ttl_ms)
    router = TriRouter(venue=venue)

    if venue != "binance":
        raise SystemExit("Only Binance triangular feed wired. Extend feed/router for other venues.")

    feed = BinanceTriWS(bus, (symbols.ab_stream, symbols.bc_stream, symbols.ac_stream))

    await asyncio.gather(
        asyncio.create_task(feed.start()),
        asyncio.create_task(tri_loop(bus, engine, risk, router, symbols, notional_a, log_json)),
    )


if __name__ == "__main__":
    asyncio.run(main())
