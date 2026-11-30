"""The Chief of Staff and the six agents of the desk."""

from .chief import ChiefOfStaff
from .portfolio import PortfolioManager
from .researcher import StrategyResearcher
from .risk import RiskOfficer
from .scout import MarketScout
from .trader import ExecutionTrader
from .validator import Validator

TEAM = [MarketScout, StrategyResearcher, Validator, PortfolioManager, RiskOfficer, ExecutionTrader]
ALL = [ChiefOfStaff, *TEAM]

__all__ = [
    "ALL",
    "TEAM",
    "ChiefOfStaff",
    "ExecutionTrader",
    "MarketScout",
    "PortfolioManager",
    "RiskOfficer",
    "StrategyResearcher",
    "Validator",
]
