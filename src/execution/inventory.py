from typing import Dict, Tuple

Number = float


def load_balances(wallet: Dict[str, Number], syms) -> Dict[str, Number]:
    """Map exchange wallet into canonical A/B/C slots."""
    return {
        "A": float(wallet.get(syms.a, 0.0)),
        "B": float(wallet.get(syms.b, 0.0)),
        "C": float(wallet.get(syms.c, 0.0)),
    }


def ensure_cycle_capacity(
    balances: Dict[str, Number],
    direction: str,
    notional_a: Number,
    entry_price: Number,
) -> Tuple[bool, str]:
    available_a = balances.get("A", 0.0)
    need_a = float(notional_a)
    if available_a + 1e-12 < need_a:
        return False, f"need_A={need_a:.6f} have_A={available_a:.6f}"
    return True, ""


def apply_fill_estimate(
    balances: Dict[str, Number],
    direction: str,
    side: str,
    leg: str,
    filled_amount_a: Number,
    price_used: Number,
    fee: Number,
) -> None:
    fee_factor = 1.0 - float(fee)
    amt_a = float(filled_amount_a)
    price = float(price_used)

    if leg == "AB":
        if side == "buy":
            balances["A"] -= amt_a
            balances["B"] += (amt_a / price) * fee_factor
        else:
            balances["B"] -= amt_a / price
            balances["A"] += amt_a * fee_factor
    elif leg == "AC":
        if side == "buy":
            balances["A"] -= amt_a
            balances["C"] += (amt_a / price) * fee_factor
        else:
            balances["C"] -= amt_a / price
            balances["A"] += amt_a * fee_factor


def choose_first_leg(direction: str) -> Tuple[str, str]:
    return ("AB", "buy") if direction == "AB->BC->CA" else ("AC", "buy")
