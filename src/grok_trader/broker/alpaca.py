"""Optional Alpaca PAPER account adapter (free at alpaca.markets). Live endpoints are deliberately not supported.

Set ALPACA_API_KEY and ALPACA_SECRET_KEY, then `execution.broker: alpaca_paper` in desk.yaml.
"""

from __future__ import annotations

import os

import httpx

from ..state import Blackboard, iso
from .paper import Fill

PAPER_URL = "https://paper-api.alpaca.markets"


def to_alpaca(symbol: str) -> str:
    """BTC-USD (Yahoo style) -> BTC/USD (Alpaca crypto). Stocks are unchanged."""
    s = symbol.upper()
    if s.endswith("-USD"):
        return s[:-4] + "/USD"
    return s


def from_alpaca(symbol: str) -> str:
    s = symbol.upper()
    if s.endswith("/USD"):
        return s[:-4] + "-USD"
    if s.endswith("USD") and len(s) > 3 and "/" not in s and s[:-3].isalpha() and len(s) <= 8:
        return s[:-3] + "-USD"  # Alpaca reports crypto positions as BTCUSD
    return s


class AlpacaPaperBroker:
    name = "alpaca_paper"

    def __init__(self, board: Blackboard, client: httpx.Client | None = None):
        key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
        if client is None and not (key and secret):
            raise RuntimeError("Set ALPACA_API_KEY and ALPACA_SECRET_KEY to use the Alpaca paper broker")
        self.board = board
        self.client = client or httpx.Client(
            base_url=PAPER_URL,
            timeout=20.0,
            headers={"APCA-API-KEY-ID": key or "", "APCA-API-SECRET-KEY": secret or ""},
        )

    def positions(self) -> dict[str, float]:
        r = self.client.get("/v2/positions")
        r.raise_for_status()
        return {from_alpaca(p["symbol"]): float(p["qty"]) for p in r.json()}

    def equity(self, prices: dict[str, float] | None = None) -> float:
        r = self.client.get("/v2/account")
        r.raise_for_status()
        return float(r.json()["equity"])

    def submit(self, symbol: str, side: str, qty: float, price: float) -> Fill:
        crypto = symbol.upper().endswith("-USD")
        body = {
            "symbol": to_alpaca(symbol),
            "qty": f"{qty:.6f}" if crypto else f"{qty:.4f}",
            "side": side,
            "type": "market",
            "time_in_force": "gtc" if crypto else "day",
        }
        r = self.client.post("/v2/orders", json=body)
        r.raise_for_status()
        order = r.json()
        fill_px = float(order.get("filled_avg_price") or price)
        slip = (fill_px / price - 1.0) * 1e4 * (1 if side == "buy" else -1) if price else 0.0
        return Fill(symbol, side, qty, fill_px, 0.0, round(slip, 2))

    def mark(self, prices: dict[str, float], at: str | None = None) -> float:
        eq = self.equity(prices)
        hist = self.board.read("equity_history", []) or []
        hist.append({"at": at or iso(), "equity": round(eq, 2)})
        self.board.write("equity_history", hist[-5000:])
        return eq

    def equity_history(self) -> list[dict]:
        return self.board.read("equity_history", []) or []
