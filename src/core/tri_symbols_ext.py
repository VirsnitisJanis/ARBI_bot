from core.tri_symbols import TriSymbolSet
from core.tri_symbols import mk_tri_symbols as base_mk_tri_symbols


def _kraken_symbols(a: str, b: str, c: str) -> TriSymbolSet:
    ab = f"{b}/{a}"
    bc = f"{c}/{b}"
    ac = f"{c}/{a}"
    return TriSymbolSet(
        ab_ccxt=ab,
        bc_ccxt=bc,
        ac_ccxt=ac,
        ab_stream=ab,
        bc_stream=bc,
        ac_stream=ac,
        a=a.upper(),
        b=b.upper(),
        c=c.upper(),
    )


def _kucoin_symbols(a: str, b: str, c: str) -> TriSymbolSet:
    ab = f"{b}/{a}"
    bc = f"{c}/{b}"
    ac = f"{c}/{a}"
    conv = lambda sym: sym.replace("/", "-")
    return TriSymbolSet(
        ab_ccxt=ab,
        bc_ccxt=bc,
        ac_ccxt=ac,
        ab_stream=conv(ab),
        bc_stream=conv(bc),
        ac_stream=conv(ac),
        a=a.upper(),
        b=b.upper(),
        c=c.upper(),
    )


def mk_tri_symbols_any(venue: str, a: str, b: str, c: str) -> TriSymbolSet:
    venue = venue.lower()
    try:
        return base_mk_tri_symbols(venue, a, b, c)
    except ValueError:
        if venue == "kraken":
            return _kraken_symbols(a, b, c)
        if venue == "kucoin":
            return _kucoin_symbols(a, b, c)
        raise
