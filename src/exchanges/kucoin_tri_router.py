from core.tri_symbols import TriSymbolSet


class KucoinTriRouter:
    def execute(self, direction: str, symbols: TriSymbolSet, notional_a: float):
        return {
            "dry_run": True,
            "venue": "kucoin",
            "direction": direction,
            "notional_a": notional_a,
            "symbols": {
                "AB": symbols.ab_ccxt,
                "BC": symbols.bc_ccxt,
                "AC": symbols.ac_ccxt,
            },
        }
