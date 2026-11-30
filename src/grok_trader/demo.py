"""Zero-key demo: the whole desk on a synthetic market, then a walk-forward paper replay.

The Researcher only sees history up to a cut-off. The desk then paper-trades the following bars one at a time,
filling at the next open, so every replayed trade is out of sample. Same code path as live trading.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from atsa.data import generate_bars

from .config import Settings
from .desk import Desk

DEMO_SYMBOLS = ["DEMO-A", "DEMO-B", "DEMO-C", "DEMO-D"]


@dataclass
class DemoResult:
    tested: int
    winners: int
    candidates: int
    approved: int
    rejected: int
    independent_bets: int
    replay_bars: int
    fills: int
    start_equity: float
    end_equity: float
    max_drawdown: float
    sharpe: float
    benchmark_return: float
    benchmark_drawdown: float
    benchmark_sharpe: float
    brief: str
    seconds_research: float

    @property
    def desk_return(self) -> float:
        return self.end_equity / self.start_equity - 1.0


def demo_settings(home: str | Path) -> Settings:
    s = Settings(home=str(home))
    s.markets.source = "synthetic"
    s.markets.symbols = list(DEMO_SYMBOLS)
    s.research.provider = "offline"
    s.research.seed = 7
    s.research.generations = 4
    s.schedule.scout_every_min = 0
    return s


def run_demo(
    home: str | Path = ".desk-demo", replay_bars: int = 252, revalidate_every: int = 21, logger=None, on_step=None
) -> DemoResult:
    home = Path(home)
    if home.exists():
        shutil.rmtree(home)
    s = demo_settings(home)
    desk = Desk(s, logger=logger)

    full = {sym: generate_bars(sym, seed=s.research.seed) for sym in s.markets.symbols}
    cut = len(next(iter(full.values()))) - replay_bars
    history = home / "history"
    history.mkdir(parents=True, exist_ok=True)
    for sym, b in full.items():  # the Researcher only ever sees these files
        b.slice(0, cut).to_polars().write_parquet(history / f"{sym}.parquet")
    desk.research_data = history
    desk._full = dict(full)

    def at(i: int) -> datetime:
        return datetime.fromtimestamp(
            int(full[s.markets.symbols[0]].ts[min(i, len(full[s.markets.symbols[0]].ts) - 1)]) / 1000, tz=timezone.utc
        )

    desk._cut = {sym: cut for sym in full}
    desk._clock = at(cut)
    night = desk.tick("night")
    equity = []
    for k, t in enumerate(range(cut, cut + replay_bars)):
        desk._cut = {sym: t for sym in full}
        desk._clock = at(t)
        if k and k % revalidate_every == 0:
            desk.tick("validate")
        out = desk.tick("trade")
        equity.append(out["execute"].get("equity", s.execution.starting_cash))
        if on_step:
            on_step(k + 1, replay_bars, equity[-1])
    chief = desk.agents["chief"]()

    eq = np.array(equity)
    dd = _max_dd(eq)
    end = cut + replay_bars - 1
    # equal-weight buy & hold of the same markets over the same bars, rebalanced daily
    rets = np.mean([np.diff(full[x].close[cut - 1 : end + 1]) / full[x].close[cut - 1 : end] for x in full], axis=0)
    bench_eq = np.cumprod(1 + rets)
    research = night["research"]
    val = desk.board.read("validated", {}) or {}
    port = desk.board.read("portfolio", {}) or {}
    return DemoResult(
        tested=research.get("tested", 0),
        winners=research.get("winners", 0),
        candidates=len(research.get("candidates", [])),
        approved=len(val.get("approved", [])),
        rejected=len(val.get("rejected", [])),
        independent_bets=len(port.get("strategies", [])),
        replay_bars=replay_bars,
        fills=len(desk.board.journal_rows()),
        start_equity=s.execution.starting_cash,
        end_equity=float(eq[-1]) if len(eq) else s.execution.starting_cash,
        max_drawdown=dd,
        sharpe=_sharpe(np.diff(eq) / eq[:-1]) if len(eq) > 2 else 0.0,
        benchmark_return=float(bench_eq[-1] - 1.0),
        benchmark_drawdown=_max_dd(bench_eq),
        benchmark_sharpe=_sharpe(rets),
        brief=chief.get("brief", ""),
        seconds_research=research.get("seconds", 0.0),
    )


def _max_dd(eq: np.ndarray) -> float:
    return float(np.max(1 - eq / np.maximum.accumulate(eq))) if len(eq) else 0.0


def _sharpe(r: np.ndarray, ppy: float = 252.0) -> float:
    return float(r.mean() / r.std() * np.sqrt(ppy)) if len(r) > 1 and r.std() > 0 else 0.0
