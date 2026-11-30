"""Market Scout: reads every chart with math and reports the regime of each market."""

from __future__ import annotations

from atsa.research.analyst import analyze

from ..config import periods_per_year
from ..data import last_bar_time
from ..state import iso
from .base import Agent


class MarketScout(Agent):
    name = "scout"
    title = "Market Scout"
    mission = "Reads every market hourly: trend, volatility, Hurst, fair value, RSI."
    never = "Never recommends a trade. It only describes the market."

    def run(self) -> dict:
        s = self.desk.settings
        before = {r["symbol"]: r for r in (self.board.read("scout", {}) or {}).get("markets", [])}
        rows, changes = [], []
        for sym in s.markets.symbols:
            bars = self.desk.bars(sym)
            b = analyze(bars, periods_per_year(s.markets.interval, s.markets.source, sym))
            vol, trend = b.get("volatility", {}), b.get("trend", {})
            char, fv, rets = b.get("market_character", {}), b.get("fair_value", {}), b.get("returns", {})
            row = {
                "symbol": sym,
                "price": b.get("last_price"),
                "last_bar": iso(last_bar_time(bars)),
                "trend": trend.get("state"),
                "vol_regime": vol.get("regime"),
                "ann_vol": vol.get("ann_vol_20"),
                "vol_percentile": vol.get("vol_percentile"),
                "hurst": char.get("hurst"),
                "character": char.get("verdict"),
                "mispricing_z": fv.get("mispricing_z_60"),
                "rsi_14": fv.get("rsi_14"),
                "ret_1w": rets.get("1w"),
                "ret_1m": rets.get("1m"),
            }
            prev = before.get(sym)
            if prev and (prev.get("trend"), prev.get("vol_regime")) != (row["trend"], row["vol_regime"]):
                msg = f"{sym}: {prev.get('trend')}/{prev.get('vol_regime')} -> {row['trend']}/{row['vol_regime']}"
                changes.append(msg)
                self._event(self.name, "regime_change", msg, symbol=sym)
            rows.append(row)
        self.board.write("scout", {"at": iso(self.desk.now()), "markets": rows, "changes": changes})
        up = sum(r["trend"] == "uptrend" for r in rows)
        return {"summary": f"{len(rows)} markets read, {up} in uptrend, {len(changes)} regime changes", "markets": rows}
