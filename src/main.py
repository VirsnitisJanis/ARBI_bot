import asyncio
import os

from dotenv import load_dotenv

from core.arbitrage_engine import ArbitrageEngine
from core.price_bus import PriceBus
from exchanges.trader_rest import TraderREST
from feeds.binance_ws import BinanceWS
from feeds.kraken_ws import KrakenWS
from feeds.kucoin_ws import KucoinWS
from risk.riskguard import RiskGuard


async def arbitrage_loop(bus: PriceBus, engine: ArbitrageEngine, trader: TraderREST, risk: RiskGuard):
    pairs = {
        "binance": "BTC/USDT",
        "kraken": "BTC/USDT",
        "kucoin": "BTC-USDT",
    }
    while True:
        snapshot = await bus.snapshot()
        if not risk.fresh(snapshot):
            await asyncio.sleep(0.25)
            continue

        condensed = {
            venue: {"bid": data["bid"], "ask": data["ask"]}
            for venue, data in snapshot.items()
        }
        decision = engine.decision(condensed)
        if decision:
            size = engine.size()
            print(
                f"[SIG] BUY {decision['buy']} {decision['buy_px']} / "
                f"SELL {decision['sell']} {decision['sell_px']} "
                f"spread={decision['spread'] * 100:.3f}% size={size}"
            )
            if os.getenv("DRY_RUN", "1") != "1":
                buy_symbol = pairs[decision["buy"]]
                sell_symbol = pairs[decision["sell"]]
                print(trader.market(decision["buy"], buy_symbol, "buy", size))
                print(trader.market(decision["sell"], sell_symbol, "sell", size))
        await asyncio.sleep(0.1)


async def main():
    load_dotenv()

    bus = PriceBus()
    engine = ArbitrageEngine()
    trader = TraderREST()
    risk = RiskGuard()

    tasks = [
        asyncio.create_task(BinanceWS(bus).start()),
        asyncio.create_task(KrakenWS(bus).start()),
        asyncio.create_task(KucoinWS(bus).start()),
        asyncio.create_task(arbitrage_loop(bus, engine, trader, risk)),
    ]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
