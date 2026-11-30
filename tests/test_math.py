import math

import numpy as np

from grok_trader.agents.portfolio import select_uncorrelated, vol_target_weights
from grok_trader.agents.risk import reduce_only, throttle
from grok_trader.agents.validator import drift_z
from grok_trader.config import is_crypto, periods_per_year


def test_drift_z_matches_lo_standard_error():
    # SR 0.1 per period over 250 obs -> se = sqrt((1 + 0.005) / 250) = 0.0634
    z = drift_z(0.0, 0.1, 250)
    assert math.isclose(z, -0.1 / math.sqrt(1.005 / 250), rel_tol=1e-9)
    assert drift_z(0.1, 0.1, 250) == 0.0
    assert drift_z(0.5, 0.1, 1) == 0.0


def test_drawdown_throttle_is_linear_and_floors_at_zero():
    assert throttle(0.0, 0.15) == 1.0
    assert math.isclose(throttle(0.075, 0.15), 0.5)
    assert throttle(0.15, 0.15) == 0.0
    assert throttle(0.30, 0.15) == 0.0


def test_reduce_only_never_adds_or_flips():
    assert reduce_only(0.3, 0.0) == 0.0  # no new position
    assert reduce_only(0.5, 0.3) == 0.3  # no adding
    assert reduce_only(0.1, 0.3) == 0.1  # shrinking is fine
    assert reduce_only(0.0, 0.3) == 0.0  # closing is fine
    assert reduce_only(-0.2, 0.3) == 0.0  # flip -> just close


def test_correlation_cap_merges_duplicates_and_keeps_best():
    rng = np.random.default_rng(1)
    a = rng.normal(0, 0.01, 300)
    b = a + rng.normal(0, 0.0005, 300)  # near copy of a
    c = rng.normal(0, 0.01, 300)  # independent
    kept, merged = select_uncorrelated([a, b, c], scores=[1.0, 2.0, 0.5], cap=0.7)
    assert kept == [1, 2]  # b beats a on score, c is independent
    assert merged == {0: 1}


def test_vol_target_scales_portfolio_to_target():
    rng = np.random.default_rng(2)
    rets = [rng.normal(0, 0.01, 500), rng.normal(0, 0.02, 500)]
    w, scale, sigma = vol_target_weights(rets, [252.0, 252.0], target=0.10, cap=10.0)
    assert w[0] > w[1]  # inverse volatility
    port = w[0] * rets[0] + w[1] * rets[1]
    assert math.isclose(port.std() * math.sqrt(252), 0.10, rel_tol=1e-6)
    capped, _, _ = vol_target_weights(rets, [252.0, 252.0], target=0.10, cap=0.2)
    assert max(capped) <= 0.2


def test_crypto_annualization():
    assert is_crypto("BTC-USD") and is_crypto("ETHUSDT") and not is_crypto("SPY")
    assert periods_per_year("1d", "yahoo", "BTC-USD") == 365.0
    assert periods_per_year("1d", "yahoo", "SPY") == 252.0
    assert periods_per_year("1h", "yahoo", "SPY") == 252.0 * 6.5
