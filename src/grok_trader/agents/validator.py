"""Validator: re-tests every candidate independently, on fresh data, with higher costs. Never trusts the Researcher."""

from __future__ import annotations

import math

from atsa.backtest.evaluate import evaluate_strategy
from atsa.config import BacktestConfig
from atsa.dsl.strategy import Strategy

from ..config import periods_per_year
from ..state import iso
from .base import Agent


def drift_z(sr_now: float, sr_then: float, n_obs: int) -> float:
    """Standard errors between today's per-period Sharpe and the research Sharpe (Lo, 2002)."""
    if n_obs < 2:
        return 0.0
    se = math.sqrt((1.0 + 0.5 * sr_then**2) / n_obs)
    return (sr_now - sr_then) / se if se > 0 else 0.0


class Validator(Agent):
    name = "validate"
    title = "Validator"
    mission = "Re-tests every candidate on fresh data at 1.5x costs. Rejects the weak."
    never = "Never edits a strategy. It only accepts or rejects."

    def run(self) -> dict:
        s, v = self.desk.settings, self.desk.settings.validator
        research = self.board.read("research", {}) or {}
        cfg = BacktestConfig(
            fee_bps=s.execution.fee_bps * v.cost_multiplier, slippage_bps=s.execution.slippage_bps * v.cost_multiplier
        )
        approved, rejected = [], []
        for c in research.get("candidates", []):
            sym = c["symbol"]
            bars = self.desk.bars(sym)
            ppy = periods_per_year(s.markets.interval, s.markets.source, sym)
            ev = evaluate_strategy(bars, Strategy.model_validate(c["spec"]), cfg, ppy)
            if ev.error:
                rejected.append({"id": c["id"], "symbol": sym, "name": c["name"], "reasons": [ev.error]})
                continue
            z = drift_z(ev.sr_per_period, c.get("sr_per_period", 0.0), len(ev.returns))
            checks = {
                "trades": (ev.full["trades"], ev.full["trades"] >= v.min_trades, f">= {v.min_trades}"),
                "sharpe_oos": (
                    round(ev.out_of_sample["sharpe"], 3),
                    ev.out_of_sample["sharpe"] >= v.min_sharpe_oos,
                    f">= {v.min_sharpe_oos}",
                ),
                "stress_sharpe": (
                    round(ev.stress_sharpe, 3),
                    ev.stress_sharpe >= v.min_stress_sharpe,
                    f">= {v.min_stress_sharpe} at {2 * v.cost_multiplier:g}x costs",
                ),
                "dsr": (c.get("dsr", 0.0), c.get("dsr", 0.0) >= v.min_dsr, f">= {v.min_dsr}"),
                "drift_z": (round(z, 2), z >= v.max_drift_z, f">= {v.max_drift_z}"),
            }
            reasons = [f"{k} {val} (needs {need})" for k, (val, ok, need) in checks.items() if not ok]
            row = {
                "id": c["id"],
                "symbol": sym,
                "name": c["name"],
                "agent": c.get("agent"),
                "spec": c["spec"],
                "score": c.get("score", 0.0),
                "checks": {k: {"value": val, "pass": ok, "needs": need} for k, (val, ok, need) in checks.items()},
            }
            if reasons:
                rejected.append({**row, "reasons": reasons})
                self._event(self.name, "rejected", f"{sym} {c['name'][:50]}: {reasons[0]}", id=c["id"])
            else:
                lb = s.portfolio.lookback_bars
                approved.append(
                    {
                        **row,
                        "sharpe_oos": checks["sharpe_oos"][0],
                        "ann_vol": ev.full.get("ann_vol", 0.0),
                        "returns": [round(float(x), 6) for x in ev.returns[-lb:]],
                    }
                )
        self.board.write(
            "validated",
            {
                "at": iso(self.desk.now()),
                "research_run": research.get("run_id"),
                "approved": approved,
                "rejected": rejected,
            },
        )
        return {
            "summary": f"{len(approved)} approved, {len(rejected)} rejected of "
            f"{len(research.get('candidates', []))} candidates",
            "approved": len(approved),
            "rejected": len(rejected),
        }
