"""Built-in paper broker. No account, no keys: fills at the latest price plus slippage and fees.

The account lives in one JSON file, so every fill and every equity mark can be audited.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..state import Blackboard, iso


@dataclass
class Fill:
    symbol: str
    side: str
    qty: float
    price: float
    fee: float
    slippage_bps: float

    @property
    def notional(self) -> float:
        return self.qty * self.price


class PaperBroker:
    name = "paper"

    def __init__(self, board: Blackboard, starting_cash: float, fee_bps: float, slippage_bps: float):
        self.board = board
        self.fee_bps = fee_bps
        self.slippage_bps = slippage_bps
        acct = board.read("account")
        if acct is None:
            acct = {
                "cash": starting_cash,
                "positions": {},
                "starting_cash": starting_cash,
                "created": iso(),
                "equity_history": [],
            }
            board.write("account", acct)
        self.acct = acct

    # ---- read ----
    def positions(self) -> dict[str, float]:
        return {k: float(v["qty"]) for k, v in self.acct["positions"].items() if abs(float(v["qty"])) > 1e-12}

    def equity_history(self) -> list[dict]:
        return list(self.acct.get("equity_history", []))

    def equity(self, prices: dict[str, float]) -> float:
        value = sum(
            q * prices.get(sym, float(self.acct["positions"][sym]["last"])) for sym, q in self.positions().items()
        )
        return float(self.acct["cash"] + value)

    # ---- write ----
    def submit(self, symbol: str, side: str, qty: float, price: float) -> Fill:
        sign = 1.0 if side == "buy" else -1.0
        fill_px = price * (1.0 + sign * self.slippage_bps / 1e4)
        fee = qty * fill_px * self.fee_bps / 1e4
        pos = self.acct["positions"].setdefault(symbol, {"qty": 0.0, "avg_price": 0.0, "last": fill_px})
        old_q = float(pos["qty"])
        new_q = old_q + sign * qty
        if old_q == 0 or (old_q > 0) == (sign > 0):  # opening or adding
            pos["avg_price"] = (abs(old_q) * pos["avg_price"] + qty * fill_px) / max(abs(new_q), 1e-12)
        elif abs(new_q) > 1e-12 and (new_q > 0) != (old_q > 0):  # flipped through zero
            pos["avg_price"] = fill_px
        pos["qty"] = new_q
        pos["last"] = fill_px
        self.acct["cash"] -= sign * qty * fill_px + fee
        if abs(new_q) <= 1e-12:
            self.acct["positions"].pop(symbol, None)
        self.board.write("account", self.acct)
        return Fill(symbol, side, qty, fill_px, fee, self.slippage_bps)

    def mark(self, prices: dict[str, float], at: str | None = None) -> float:
        for sym, pos in self.acct["positions"].items():
            if sym in prices:
                pos["last"] = prices[sym]
        eq = self.equity(prices)
        hist = self.acct.setdefault("equity_history", [])
        hist.append({"at": at or iso(), "equity": round(eq, 2)})
        self.acct["equity_history"] = hist[-5000:]
        self.board.write("account", self.acct)
        return eq
