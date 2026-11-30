"""Brokers. Paper only: the built-in simulator (default) or an Alpaca paper account."""

from __future__ import annotations

from ..config import Settings
from ..state import Blackboard
from .paper import Fill, PaperBroker


def make_broker(s: Settings, board: Blackboard):
    if s.execution.broker == "alpaca_paper":
        from .alpaca import AlpacaPaperBroker

        return AlpacaPaperBroker(board)
    return PaperBroker(board, s.execution.starting_cash, s.execution.fee_bps, s.execution.slippage_bps)


__all__ = ["Fill", "PaperBroker", "make_broker"]
