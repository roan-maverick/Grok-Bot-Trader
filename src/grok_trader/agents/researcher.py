"""Strategy Researcher: runs the overnight strategy hunt with the ai-trading-strategy-agents engine.

Six specialist sub-agents (momentum, mean reversion, volatility, fair value, regime, seasonality) plus an
evolver pitch strategies; every one is backtested with costs and must pass the engine's 7-test gate.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from atsa.backtest.gate import distinct
from atsa.config import Settings as EngineSettings
from atsa.pipeline import Pipeline
from rich.console import Console

from ..data import data_config
from ..state import iso
from .base import Agent


def engine_settings(desk) -> EngineSettings:
    s = desk.settings
    e = EngineSettings()
    e.llm.provider = s.research.provider
    e.llm.model = s.research.model
    e.data = data_config(s)
    if desk.research_data is not None:  # demo: research only sees history up to the cut-off
        e.data.source, e.data.path = "csv", str(desk.research_data)
    e.swarm.generations = s.research.generations
    e.swarm.strategies_per_agent = s.research.strategies_per_agent
    e.swarm.seed = s.research.seed
    e.backtest.fee_bps = s.execution.fee_bps
    e.backtest.slippage_bps = s.execution.slippage_bps
    e.runtime.db_path = str(Path(s.home) / "engine.db")
    e.runtime.reports_dir = str(Path(s.home) / "reports" / "research")
    e.runtime.parallel_symbols = 3
    return e


class StrategyResearcher(Agent):
    name = "research"
    title = "Strategy Researcher"
    mission = "Overnight hunt: 6 sub-agents + an evolver pitch and backtest strategies."
    never = "Never approves its own strategies. It hands candidates to the Validator."

    def run(self) -> dict:
        keep = self.desk.settings.research.keep_per_symbol
        pipe = Pipeline(engine_settings(self.desk), console=Console(quiet=True))
        try:
            cyc = asyncio.run(pipe.run_cycle())
        finally:
            pipe.close()
        candidates = []
        for sr in cyc.symbols:
            for ev in sorted(distinct(sr.winners), key=lambda e: e.score, reverse=True)[:keep]:
                candidates.append(
                    {
                        "id": ev.strategy.id,
                        "symbol": ev.symbol,
                        "name": ev.strategy.name,
                        "agent": ev.strategy.agent,
                        "spec": ev.strategy.spec(),
                        "thesis": ev.strategy.thesis[:300],
                        "sharpe_is": round(ev.in_sample.get("sharpe", 0.0), 3),
                        "sharpe_oos": round(ev.out_of_sample.get("sharpe", 0.0), 3),
                        "dsr": round(ev.dsr, 3),
                        "trades": ev.full.get("trades", 0),
                        "score": round(ev.score, 4),
                        "sr_per_period": float(ev.sr_per_period),
                        "n_obs": int(len(ev.returns) if ev.returns is not None else 0),
                    }
                )
        doc = {
            "at": iso(self.desk.now()),
            "run_id": cyc.run_id,
            "tested": cyc.tested,
            "winners": len(cyc.winners),
            "seconds": round(cyc.seconds, 2),
            "report": cyc.report_md,
            "candidates": candidates,
        }
        self.board.write("research", doc)
        self._event(
            self.name,
            "hunt_done",
            f"{cyc.tested} tested, {len(cyc.winners)} passed, {len(candidates)} sent to Validator",
        )
        return {
            "summary": f"{cyc.tested} strategies tested, {len(cyc.winners)} passed the gate, "
            f"{len(candidates)} distinct candidates",
            **doc,
        }
