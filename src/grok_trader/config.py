"""Desk configuration: one YAML file (desk.yaml) with safe defaults for every field."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import yaml
from atsa.config import load_dotenv
from pydantic import BaseModel, Field, field_validator

DEFAULT_CONFIG = "desk.yaml"


class MarketsConfig(BaseModel):
    source: Literal["synthetic", "csv", "yahoo", "binance"] = "yahoo"
    symbols: list[str] = Field(default_factory=lambda: ["SPY", "QQQ", "NVDA", "BTC-USD", "ETH-USD", "SOL-USD"])
    interval: str = "1d"
    start: str = "2016-01-01"
    csv_path: str | None = None


class ResearchConfig(BaseModel):
    provider: str = "offline"  # offline (no key) | xai | gemini | openai | anthropic | openrouter | ollama ...
    model: str | None = None  # e.g. your Grok model id when provider = xai
    generations: int = 3
    strategies_per_agent: int = 6
    keep_per_symbol: int = 3  # best distinct strategies handed to the Validator per symbol
    seed: int | None = None


class ValidatorConfig(BaseModel):
    cost_multiplier: float = 1.5  # re-test every strategy with 50% higher fees + slippage
    min_sharpe_oos: float = 0.5
    min_stress_sharpe: float = 0.0
    min_trades: int = 20
    min_dsr: float = 0.90
    max_drift_z: float = -2.0  # reject when today's Sharpe is this many standard errors below research


class PortfolioConfig(BaseModel):
    vol_target: float = 0.12  # annual portfolio volatility target
    max_strategy_weight: float = 0.30
    max_symbol_weight: float = 0.35
    corr_cap: float = 0.70  # two strategies more correlated than this count as one bet
    lookback_bars: int = 252
    allow_short: bool = False


class RiskConfig(BaseModel):
    max_gross: float = 1.0  # sum of |weights| <= 1x equity
    daily_loss_halt: float = 0.02  # down 2% today -> only risk-reducing orders
    max_drawdown: float = 0.15  # linear throttle, flatten at 15% from peak
    max_data_age_hours: float = 72.0  # stale data -> no new risk (ignored for synthetic/csv)


class ExecutionConfig(BaseModel):
    broker: Literal["paper", "alpaca_paper"] = "paper"
    starting_cash: float = 100_000.0
    fee_bps: float = 5.0
    slippage_bps: float = 5.0
    rebalance_band: float = 0.02  # ignore changes smaller than 2% of equity
    min_order_usd: float = 25.0


class ScheduleConfig(BaseModel):
    timezone: str = "America/New_York"
    scout_every_min: float = 60
    trade_every_min: float = 15
    validate_every_min: float = 360
    research_at_utc: str = "02:00"
    brief_at: list[str] = Field(default_factory=lambda: ["07:30", "16:30"])

    @field_validator("research_at_utc", "brief_at", mode="before")
    @classmethod
    def _hhmm(cls, v):
        """YAML reads an unquoted 16:30 as the number 990 (minutes). Turn it back into "16:30"."""
        fix = lambda x: f"{x // 60:02d}:{x % 60:02d}" if isinstance(x, int) else x  # noqa: E731
        return [fix(x) for x in v] if isinstance(v, list) else fix(v)


class Settings(BaseModel):
    markets: MarketsConfig = Field(default_factory=MarketsConfig)
    research: ResearchConfig = Field(default_factory=ResearchConfig)
    validator: ValidatorConfig = Field(default_factory=ValidatorConfig)
    portfolio: PortfolioConfig = Field(default_factory=PortfolioConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    home: str = ".desk"  # state, journal, engine database and reports live here


def load_settings(path: str | Path | None = None) -> Settings:
    load_dotenv()  # API keys from a local .env file (never committed)
    p = Path(path or os.environ.get("GBT_CONFIG", DEFAULT_CONFIG))
    if not p.exists():
        if path:
            raise FileNotFoundError(f"Config file not found: {p}")
        return Settings()
    return Settings.model_validate(yaml.safe_load(p.read_text()) or {})


def write_settings(settings: Settings, path: str | Path = DEFAULT_CONFIG) -> Path:
    p = Path(path)
    p.write_text(yaml.safe_dump(settings.model_dump(), sort_keys=False))
    return p


def is_crypto(symbol: str, source: str = "") -> bool:
    s = symbol.upper()
    return source == "binance" or s.endswith(("-USD", "USDT", "/USD", "-USDT", "USDC"))


def periods_per_year(interval: str, source: str, symbol: str = "") -> float:
    """Bars per year. Crypto trades every day (365), stocks about 252 sessions."""
    crypto = is_crypto(symbol, source)
    days = 365.0 if crypto else 252.0
    unit, n = interval[-1], float(interval[:-1] or 1)
    if unit == "d":
        return days / n
    if unit == "h":
        return days * (24.0 if crypto else 6.5) / n
    if unit == "m":
        return days * (1440.0 if crypto else 390.0) / n
    if unit == "w":
        return 52.0 / n
    return days
