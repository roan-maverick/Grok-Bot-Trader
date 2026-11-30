"""Portfolio Manager: turns approved strategies into one portfolio.

1. Correlation cap: strategies more correlated than corr_cap are one bet; only the best one is kept.
2. Inverse-volatility weights: w_i proportional to 1 / sigma_i.
3. Volatility target: scale so portfolio volatility = vol_target, cap each strategy at max_strategy_weight.
4. Today's signal from each strategy (long / flat / short) becomes a target weight per symbol.
"""

from __future__ import annotations

import math

import numpy as np
from atsa.backtest.engine import run_backtest
from atsa.dsl.strategy import Strategy

from ..config import periods_per_year
from ..state import iso
from .base import Agent


def select_uncorrelated(rets: list[np.ndarray], scores: list[float], cap: float) -> tuple[list[int], dict[int, int]]:
    """Greedy by score: keep a strategy only if |corr| <= cap with every strategy already kept."""
    order = sorted(range(len(rets)), key=lambda i: scores[i], reverse=True)
    kept: list[int] = []
    merged: dict[int, int] = {}
    for i in order:
        clash = None
        for j in kept:
            n = min(len(rets[i]), len(rets[j]))
            a, b = rets[i][-n:], rets[j][-n:]
            if n > 5 and a.std() > 0 and b.std() > 0 and abs(float(np.corrcoef(a, b)[0, 1])) > cap:
                clash = j
                break
        if clash is None:
            kept.append(i)
        else:
            merged[i] = clash
    return kept, merged


def vol_target_weights(
    rets: list[np.ndarray], ppys: list[float], target: float, cap: float
) -> tuple[list[float], float, float]:
    """Inverse-vol weights scaled to a portfolio volatility target. Returns (weights, scale, portfolio_vol)."""
    vols = [max(float(r.std()) * math.sqrt(p), 1e-6) for r, p in zip(rets, ppys, strict=True)]
    raw = np.array([1.0 / v for v in vols])
    w = raw / raw.sum()
    n = min(len(r) for r in rets)
    port = np.sum([wi * r[-n:] for wi, r in zip(w, rets, strict=True)], axis=0)
    sigma_p = float(port.std()) * math.sqrt(float(np.mean(ppys))) if n > 1 else 0.0
    scale = target / sigma_p if sigma_p > 1e-9 else 1.0
    return [min(float(x) * scale, cap) for x in w], scale, sigma_p


class PortfolioManager(Agent):
    name = "portfolio"
    title = "Portfolio Manager"
    mission = "Merges correlated bets, inverse-vol weights, scales to a vol target."
    never = "Never sends an order. Its targets go to the Risk Officer first."

    def signal(self, spec: dict, symbol: str) -> int:
        """Position the strategy wants at the next bar: +1 long, 0 flat, -1 short."""
        bars = self.desk.bars(symbol)
        res = run_backtest(bars, Strategy.model_validate(spec), 0.0, 0.0, True)
        return int(res.next_position)

    def run(self) -> dict:
        s, p = self.desk.settings, self.desk.settings.portfolio
        approved = (self.board.read("validated", {}) or {}).get("approved", [])
        if not approved:
            self.board.write("portfolio", {"at": iso(self.desk.now()), "strategies": [], "merged": [], "targets": {}})
            return {"summary": "no approved strategies yet, all targets flat", "targets": {}}
        rets = [np.asarray(a["returns"], dtype=float) for a in approved]
        ppys = [periods_per_year(s.markets.interval, s.markets.source, a["symbol"]) for a in approved]
        kept, merged = select_uncorrelated(rets, [a["score"] for a in approved], p.corr_cap)
        weights, scale, sigma_p = vol_target_weights(
            [rets[i] for i in kept], [ppys[i] for i in kept], p.vol_target, p.max_strategy_weight
        )
        strategies, targets = [], {}
        for i, w in zip(kept, weights, strict=True):
            a = approved[i]
            sig = self.signal(a["spec"], a["symbol"])
            if sig < 0 and not p.allow_short:
                sig = 0
            targets[a["symbol"]] = targets.get(a["symbol"], 0.0) + w * sig
            strategies.append(
                {
                    "id": a["id"],
                    "symbol": a["symbol"],
                    "name": a["name"],
                    "weight": round(w, 4),
                    "signal": sig,
                    "ann_vol": round(float(rets[i].std() * math.sqrt(ppys[i])), 4),
                }
            )
        targets = {k: round(max(-p.max_symbol_weight, min(p.max_symbol_weight, v)), 4) for k, v in targets.items()}
        merged_rows = [{"id": approved[i]["id"], "into": approved[j]["id"]} for i, j in merged.items()]
        doc = {
            "at": iso(self.desk.now()),
            "strategies": strategies,
            "merged": merged_rows,
            "targets": targets,
            "vol_target": p.vol_target,
            "portfolio_vol_unscaled": round(sigma_p, 4),
            "scale": round(scale, 3),
        }
        self.board.write("portfolio", doc)
        live = sum(1 for x in strategies if x["signal"] != 0)
        return {
            "summary": f"{len(strategies)} independent bets ({len(merged_rows)} merged), {live} active, "
            f"gross target {sum(abs(v) for v in targets.values()):.0%}",
            **doc,
        }
