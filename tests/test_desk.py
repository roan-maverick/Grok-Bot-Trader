import json
from datetime import datetime, timezone

import pytest
from typer.testing import CliRunner

from grok_trader.cli import app
from grok_trader.demo import run_demo
from grok_trader.supervisor import Job


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    home = tmp_path_factory.mktemp("desk")
    return home, run_demo(home, replay_bars=60, revalidate_every=20)


def test_demo_runs_every_agent_without_errors(demo):
    home, r = demo
    beats = json.loads((home / "state" / "heartbeats.json").read_text())
    assert set(beats) == {"scout", "research", "validate", "portfolio", "risk", "execute", "chief"}
    assert all(b["status"] == "ok" for b in beats.values()), beats
    assert r.tested > 100 and r.winners >= 1
    assert r.approved + r.rejected == r.candidates
    assert (home / "reports" / "latest-brief.md").read_text().startswith("# Desk Brief")


def test_demo_research_never_sees_the_replay(demo):
    home, r = demo
    research = json.loads((home / "state" / "research.json").read_text())
    replay_start = json.loads((home / "state" / "account.json").read_text())["equity_history"][0]["at"]
    assert research["at"] <= replay_start  # research ran at the cut-off, before any replayed bar


def test_journal_matches_positions(demo):
    home, _ = demo
    acct = json.loads((home / "state" / "account.json").read_text())
    rows = (home / "journal.csv").read_text().splitlines()[1:]
    net: dict[str, float] = {}
    for line in rows:
        _, sym, side, qty, *_ = line.split(",")
        net[sym] = net.get(sym, 0.0) + (float(qty) if side == "buy" else -float(qty))
    for sym, pos in acct["positions"].items():
        assert abs(net.get(sym, 0.0) - pos["qty"]) < 1e-4
    assert all(abs(q) < 1e-4 for s, q in net.items() if s not in acct["positions"])


def test_kill_switch_flattens_the_book(demo):
    from grok_trader.config import Settings
    from grok_trader.demo import demo_settings
    from grok_trader.desk import Desk

    home, _ = demo
    desk = Desk(demo_settings(home))
    desk.board.kill("test")
    out = desk.tick("trade")
    assert out["risk"]["killed"] is True
    assert all(v == 0 for v in out["risk"]["approved"].values())
    assert desk.broker.positions() == {}
    desk.board.resume()
    assert isinstance(desk.settings, Settings)


def test_interval_and_daily_jobs():
    j = Job("x", lambda: None, every_min=15)
    t0 = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)
    assert j.due(t0)
    j.mark(t0)
    assert not j.due(t0.replace(minute=10)) and j.due(t0.replace(minute=15))
    d = Job("brief", lambda: None, at=["07:30", "16:30"], tz="UTC")
    assert not d.due(t0.replace(hour=7, minute=0))
    assert d.due(t0.replace(hour=7, minute=31))
    d.mark(t0.replace(hour=7, minute=31))
    assert not d.due(t0.replace(hour=7, minute=45))
    assert d.due(t0.replace(hour=16, minute=30))
    assert not d.due(t0.replace(hour=18, minute=0))  # more than an hour late: wait for tomorrow


def test_cli_init_status_kill_resume(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    r = runner.invoke(app, ["init", "--symbols", "SPY,BTC-USD", "--capital", "25000"])
    assert r.exit_code == 0, r.output
    assert "SPY" in (tmp_path / "desk.yaml").read_text()
    assert runner.invoke(app, ["init"]).exit_code == 1  # never overwrites by accident
    r = runner.invoke(app, ["kill", "testing"])
    assert r.exit_code == 0
    st = json.loads(runner.invoke(app, ["status", "--json"]).output)
    assert st["killed"] and st["desk_running"] is False
    runner.invoke(app, ["resume"])
    assert json.loads(runner.invoke(app, ["status", "--json"]).output)["killed"] is None
