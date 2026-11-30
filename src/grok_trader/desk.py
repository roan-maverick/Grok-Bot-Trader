"""The desk: one Chief of Staff and six agents sharing a blackboard, a data feed and a paper broker."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from atsa.data.base import Bars

from .agents import ALL
from .agents.base import Agent
from .broker import make_broker
from .config import Settings
from .data import get_bars
from .state import Blackboard, now_utc

NIGHT_SHIFT = ["scout", "research", "validate"]
TRADE_LOOP = ["portfolio", "risk", "execute"]


class Desk:
    def __init__(self, settings: Settings, logger: Callable[[Agent, str, str], None] | None = None):
        self.settings = settings
        self.board = Blackboard(settings.home)
        self.agents: dict[str, Agent] = {cls.name: cls(self) for cls in ALL}
        self._broker = None
        self._logger = logger
        self._clock: datetime | None = None  # replay clock for demos and tests
        self._cut: dict[str, int] | None = None  # replay: bars visible per symbol
        self._full: dict[str, Bars] = {}
        self.research_data: Path | None = None  # replay: folder of history the Researcher may see
        self.trade_lock = threading.Lock()

    # ---- shared services ----
    @property
    def broker(self):
        if self._broker is None:
            self._broker = make_broker(self.settings, self.board)
        return self._broker

    def now(self) -> datetime:
        return self._clock or now_utc()

    def bars(self, symbol: str) -> Bars:
        if self._cut is not None:
            full = self._full.get(symbol) or get_bars(self.settings, symbol, max_age_minutes=None)
            self._full[symbol] = full
            return full.slice(0, self._cut.get(symbol, len(full)))
        return get_bars(self.settings, symbol, max_age_minutes=self.settings.schedule.scout_every_min)

    def price(self, symbol: str) -> float:
        """Execution price. Live: latest close. Replay: the open of the next bar (no look-ahead)."""
        if self._cut is not None:
            full = self._full.get(symbol) or get_bars(self.settings, symbol, max_age_minutes=None)
            self._full[symbol] = full
            i = self._cut.get(symbol, len(full))
            return float(full.open[i]) if i < len(full) else float(full.close[-1])
        return float(self.bars(symbol).close[-1])

    def log(self, agent: Agent, status: str, summary: str) -> None:
        if self._logger:
            self._logger(agent, status, summary)

    # ---- running agents ----
    def tick(self, name: str) -> dict:
        if name == "night":
            return {n: self.agents[n]() for n in NIGHT_SHIFT}
        if name == "trade":
            with self.trade_lock:
                return {n: self.agents[n]() for n in TRADE_LOOP}
        if name not in self.agents:
            raise KeyError(f"unknown agent {name!r}; choose from {', '.join([*self.agents, 'night', 'trade'])}")
        if name in TRADE_LOOP:
            with self.trade_lock:
                return self.agents[name]()
        return self.agents[name]()

    def full_cycle(self) -> dict:
        out = self.tick("night")
        out.update(self.tick("trade"))
        out["chief"] = self.agents["chief"]()
        return out
