"""Market data for every agent, through the strategy engine's loaders (Yahoo, Binance, CSV or synthetic)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from atsa.config import DataConfig
from atsa.data import load_bars
from atsa.data.base import Bars

from .config import Settings


def data_config(s: Settings) -> DataConfig:
    m = s.markets
    return DataConfig(
        source=m.source,
        symbols=list(m.symbols),
        interval=m.interval,
        start=m.start,
        path=m.csv_path,
        cache_dir=str(Path(s.home) / "cache"),
    )


def get_bars(s: Settings, symbol: str, max_age_minutes: float | None = 60.0) -> Bars:
    """Bars for one symbol. Remote data is cached and refreshed when older than max_age_minutes."""
    return load_bars(data_config(s), symbol, max_age_minutes=max_age_minutes, seed=s.research.seed)


def last_bar_time(bars: Bars) -> datetime:
    return datetime.fromtimestamp(int(bars.ts[-1]) / 1000.0, tz=timezone.utc)


def last_price(bars: Bars) -> float:
    return float(bars.close[-1])
