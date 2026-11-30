import json
import math

import httpx
import pytest

from grok_trader.broker.alpaca import AlpacaPaperBroker, from_alpaca, to_alpaca
from grok_trader.broker.paper import PaperBroker
from grok_trader.state import Blackboard


def test_paper_broker_round_trip_charges_fees_and_slippage(tmp_path):
    b = PaperBroker(Blackboard(tmp_path), starting_cash=10_000, fee_bps=5, slippage_bps=5)
    f = b.submit("SPY", "buy", 10, 100.0)
    assert math.isclose(f.price, 100.05)
    assert math.isclose(f.fee, 10 * 100.05 * 5e-4)
    assert b.positions() == {"SPY": 10}
    b.submit("SPY", "sell", 10, 100.0)
    assert b.positions() == {}
    # lost exactly spread + fees on a flat price
    expected = 10_000 - 10 * 100.05 - 10 * 100.05 * 5e-4 + 10 * 99.95 - 10 * 99.95 * 5e-4
    assert math.isclose(b.acct["cash"], expected)


def test_paper_broker_marks_equity_and_persists(tmp_path):
    board = Blackboard(tmp_path)
    b = PaperBroker(board, 1_000, 0, 0)
    b.submit("BTC-USD", "buy", 0.01, 50_000.0)
    eq = b.mark({"BTC-USD": 60_000.0}, at="2026-01-01T00:00:00+00:00")
    assert math.isclose(eq, 1_000 - 500 + 600)
    again = PaperBroker(board, 999_999, 0, 0)  # reloads the saved account
    assert again.positions() == {"BTC-USD": 0.01}
    assert again.equity_history()[-1]["equity"] == 1100.0


def test_alpaca_symbol_mapping():
    assert to_alpaca("BTC-USD") == "BTC/USD"
    assert to_alpaca("SPY") == "SPY"
    assert from_alpaca("BTC/USD") == "BTC-USD"
    assert from_alpaca("BTCUSD") == "BTC-USD"
    assert from_alpaca("NVDA") == "NVDA"


def test_alpaca_adapter_uses_paper_endpoints(tmp_path):
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append((req.method, req.url.path, json.loads(req.content) if req.content else None))
        if req.url.path == "/v2/positions":
            return httpx.Response(200, json=[{"symbol": "BTCUSD", "qty": "0.5"}, {"symbol": "SPY", "qty": "3"}])
        if req.url.path == "/v2/account":
            return httpx.Response(200, json={"equity": "12345.6"})
        if req.url.path == "/v2/orders":
            return httpx.Response(200, json={"id": "x", "filled_avg_price": "101.0"})
        return httpx.Response(404)

    client = httpx.Client(base_url="https://paper-api.alpaca.markets", transport=httpx.MockTransport(handler))
    b = AlpacaPaperBroker(Blackboard(tmp_path), client=client)
    assert b.positions() == {"BTC-USD": 0.5, "SPY": 3.0}
    assert b.equity() == 12345.6
    f = b.submit("BTC-USD", "buy", 0.25, 100.0)
    assert f.price == 101.0 and math.isclose(f.slippage_bps, 100.0)
    body = seen[-1][2]
    assert body == {"symbol": "BTC/USD", "qty": "0.250000", "side": "buy", "type": "market", "time_in_force": "gtc"}


def test_alpaca_requires_keys(tmp_path, monkeypatch):
    monkeypatch.delenv("ALPACA_API_KEY", raising=False)
    monkeypatch.delenv("ALPACA_SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError):
        AlpacaPaperBroker(Blackboard(tmp_path))
