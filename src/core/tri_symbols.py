from dataclasses import dataclass


@dataclass(frozen=True)
class TriSymbolSet:
    ab_ccxt: str
    bc_ccxt: str
    ac_ccxt: str
    ab_stream: str
    bc_stream: str
    ac_stream: str
    a: str
    b: str
    c: str


def _binance(a: str, b: str, c: str) -> TriSymbolSet:
    ab_ccxt = f"{b}/{a}"
    bc_ccxt = f"{c}/{b}"
    ac_ccxt = f"{c}/{a}"

    def stream(sym: str) -> str:
        base, quote = sym.split("/")
        return f"{base}{quote}".upper()

    return TriSymbolSet(
        ab_ccxt=ab_ccxt,
        bc_ccxt=bc_ccxt,
        ac_ccxt=ac_ccxt,
        ab_stream=stream(ab_ccxt),
        bc_stream=stream(bc_ccxt),
        ac_stream=stream(ac_ccxt),
        a=a.upper(),
        b=b.upper(),
        c=c.upper(),
    )


def mk_tri_symbols(venue: str, a: str, b: str, c: str) -> TriSymbolSet:
    venue = venue.lower()
    if venue == "binance":
        return _binance(a, b, c)
    raise ValueError(f"Unsupported venue '{venue}' for triangular markets")
