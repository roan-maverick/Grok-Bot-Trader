"""gbt: the command line Grok Bot (and you) use to run the desk."""

from __future__ import annotations

import json
import os
import platform
import signal
import sys
import threading
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table

from . import __version__
from .agents import ALL
from .config import DEFAULT_CONFIG, Settings, load_settings, write_settings

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Grok Bot Trader: a Chief of Staff and 6 AI agents running a 24/7 paper-trading desk.",
)
console = Console()

BANNER = (
    "[bold cyan]GROK BOT TRADER[/]  [dim]v" + __version__ + "[/]\n"
    "[dim]Chief of Staff + 6 agents | research overnight | validate | size | paper-trade 24/7[/]"
)
COLORS = {
    "chief": "magenta",
    "scout": "cyan",
    "research": "blue",
    "validate": "yellow",
    "portfolio": "green",
    "risk": "red",
    "execute": "white",
}
TITLES = {cls.name: cls.title for cls in ALL}


def _desk(config: Path | None = None, verbose: bool = True):
    from .desk import Desk

    def log(agent, status, summary):
        if verbose:
            color = "red" if status == "error" else COLORS.get(agent.name, "white")
            console.print(f"[{color}]{agent.title:<20}[/] {'[red]ERROR[/] ' if status == 'error' else ''}{summary}")

    return Desk(load_settings(config), logger=log)


@app.command()
def init(
    symbols: str | None = typer.Option(None, help="comma separated, e.g. SPY,QQQ,NVDA,BTC-USD,ETH-USD"),
    capital: float | None = typer.Option(None, help="starting paper capital in USD"),
    source: str | None = typer.Option(None, help="yahoo | binance | csv | synthetic"),
    interval: str | None = typer.Option(None, help="bar size, e.g. 1d or 1h"),
    provider: str | None = typer.Option(None, help="offline | xai | gemini | openai | anthropic | ..."),
    model: str | None = typer.Option(None, help="model id for the research agents"),
    path: Path = typer.Option(Path(DEFAULT_CONFIG), help="where to write the config"),
    force: bool = typer.Option(False, help="overwrite an existing config"),
):
    """Write desk.yaml with safe defaults (paper trading, hard risk limits)."""
    if path.exists() and not force:
        console.print(f"[yellow]{path} already exists. Use --force to overwrite.[/]")
        raise typer.Exit(1)
    s = Settings()
    if symbols:
        s.markets.symbols = [x.strip() for x in symbols.split(",") if x.strip()]
    if capital:
        s.execution.starting_cash = capital
    if source:
        s.markets.source = source
    if interval:
        s.markets.interval = interval
    if provider:
        s.research.provider = provider
    if model:
        s.research.model = model
    write_settings(s, path)
    console.print(
        f"[green]Wrote {path}[/]: {len(s.markets.symbols)} markets, ${s.execution.starting_cash:,.0f} paper, "
        f"research via {s.research.provider}, broker {s.execution.broker}"
    )


@app.command()
def doctor(config: Path | None = typer.Option(None, "--config", "-c")):
    """Check that this computer can run the desk. Grok Bot runs this right after cloning."""
    rows, ok_all = [], True

    def check(name, fn):
        nonlocal ok_all
        try:
            detail = fn() or "ok"
            rows.append((name, "[green]PASS[/]", str(detail)))
        except Exception as e:  # noqa: BLE001
            ok_all = False
            rows.append((name, "[red]FAIL[/]", f"{type(e).__name__}: {e}"))

    check("python", lambda: f"{platform.python_version()} ({sys.executable})")
    check("strategy engine", lambda: __import__("atsa").__version__)
    s = load_settings(config)
    check("config", lambda: f"{config or DEFAULT_CONFIG}: {len(s.markets.symbols)} markets via {s.markets.source}")
    check("state folder", lambda: _writable(Path(s.home)))

    def data_check():
        from .data import get_bars, last_bar_time

        sym = s.markets.symbols[0]
        b = get_bars(s, sym, max_age_minutes=None)
        return f"{sym}: {len(b)} bars, last {last_bar_time(b):%Y-%m-%d}"

    check("market data", data_check)

    def broker_check():
        from .broker import make_broker
        from .state import Blackboard

        b = make_broker(s, Blackboard(s.home))
        return f"{b.name} broker ready, {len(b.positions())} open positions"

    check("broker", broker_check)
    key_env = {
        "xai": "XAI_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "openrouter": "OPENROUTER_API_KEY",
    }.get(s.research.provider)

    def brain_check():
        if key_env and not os.environ.get(key_env):
            raise RuntimeError(f"{key_env} is not set (or use research.provider: offline)")
        return s.research.provider + (f" ({key_env} set)" if key_env else " (built-in strategy templates, no key)")

    check("research brain", brain_check)
    t = Table(title="gbt doctor", show_lines=False)
    for c in ("check", "result", "detail"):
        t.add_column(c)
    for r in rows:
        t.add_row(*r)
    console.print(t)
    console.print("[bold green]DOCTOR PASSED[/]" if ok_all else "[bold red]DOCTOR FOUND PROBLEMS[/]")
    raise typer.Exit(0 if ok_all else 1)


def _writable(p: Path) -> str:
    p.mkdir(parents=True, exist_ok=True)
    probe = p / ".write-test"
    probe.write_text("ok")
    probe.unlink()
    return str(p.resolve())


@app.command()
def demo(
    home: Path = typer.Option(Path(".desk-demo"), help="folder for the demo desk"),
    replay: int = typer.Option(252, help="bars to paper-trade after research (out of sample)"),
    svg: Path | None = typer.Option(None, help="save a screenshot of this run as SVG"),
):
    """Full desk on a synthetic market, no keys: research, validate, then a walk-forward paper replay."""
    from .demo import run_demo

    con = Console(record=True, width=110, highlight=False) if svg else console
    con.print(Panel.fit(BANNER, border_style="cyan"))
    roster = Table(title="THE DESK", title_style="bold", show_header=True, header_style="dim", box=None, padding=(0, 2))
    roster.add_column("agent")
    roster.add_column("job")
    for cls in ALL:
        roster.add_row(f"[{COLORS.get(cls.name, 'white')}]{cls.title}[/]", cls.mission)
    con.print(roster)
    con.print("\n[dim]Night shift on 4 synthetic markets. The Researcher only sees history up to the cut-off.[/]")
    seen: set[str] = set()

    def log(agent, status, summary):
        first = agent.name not in seen
        seen.add(agent.name)
        if status == "error" or agent.name == "chief" or (first and agent.name in ("scout", "research", "validate")):
            color = "red" if status == "error" else COLORS.get(agent.name, "white")
            con.print(f"[{color}]{agent.title:<20}[/] {summary}")

    progress = Progress(
        TextColumn("[green]Paper replay[/] {task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} bars"),
        console=con,
        transient=True,
    )
    with progress:
        task = progress.add_task("", total=replay)
        r = run_demo(
            home,
            replay,
            logger=log,
            on_step=lambda k, n, eq: progress.update(task, completed=k, description=f"equity ${eq:,.0f}"),
        )
    t = Table(title="DESK DEMO RESULT", title_style="bold cyan", show_header=False, box=None, padding=(0, 2))
    t.add_column(style="dim")
    t.add_column(style="bold")
    t.add_row("strategies tested", f"{r.tested:,}")
    t.add_row("passed the 7-test gate", f"{r.winners}")
    t.add_row("distinct candidates", f"{r.candidates}")
    t.add_row("Validator (1.5x costs)", f"{r.approved} approved / {r.rejected} rejected")
    t.add_row("independent bets", f"{r.independent_bets}")
    t.add_row("out-of-sample replay", f"{r.replay_bars} bars, {r.fills} paper fills")
    t.add_row("desk", f"{r.desk_return:+.2%} return | Sharpe {r.sharpe:.2f} | max drawdown {r.max_drawdown:.1%}")
    t.add_row(
        "equal-weight buy & hold",
        f"{r.benchmark_return:+.2%} return | Sharpe {r.benchmark_sharpe:.2f} | max drawdown {r.benchmark_drawdown:.1%}",
    )
    t.add_row("brief", r.brief)
    con.print(t)
    con.print("\n[bold green]DESK DEMO PASSED[/] [dim]synthetic data, paper only; replay results are not a forecast[/]")
    if svg:
        svg.parent.mkdir(parents=True, exist_ok=True)
        con.save_svg(str(svg), title="gbt demo")
        console.print(f"[dim]saved {svg}[/]")


@app.command()
def run(
    config: Path | None = typer.Option(None, "--config", "-c"),
    once: bool = typer.Option(False, "--once", help="run every agent once, then exit"),
):
    """Start the desk 24/7: every agent on its own schedule, in parallel."""
    desk = _desk(config)
    console.print(Panel.fit(BANNER, border_style="cyan"))
    if once:
        desk.full_cycle()
        return
    from .supervisor import run_forever

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    s = desk.settings.schedule
    console.print(
        f"[green]Desk is live.[/] scout every {s.scout_every_min:g}m | trade loop every "
        f"{s.trade_every_min:g}m | night shift {s.research_at_utc} UTC | briefs {', '.join(s.brief_at)} "
        f"{s.timezone}. Ctrl+C to stop."
    )
    try:
        run_forever(desk, stop)
    except KeyboardInterrupt:
        stop.set()


@app.command()
def tick(
    agent: str = typer.Argument(
        ..., help="scout | research | validate | portfolio | risk | execute | chief | night | trade"
    ),
    config: Path | None = typer.Option(None, "--config", "-c"),
):
    """Run one agent (or a shift) once. Used by Grok Bot routines."""
    out = _desk(config).tick(agent)
    results = out.values() if agent in ("night", "trade") else [out]
    if any(isinstance(o, dict) and o.get("status") == "error" for o in results):
        raise typer.Exit(1)


@app.command()
def status(
    config: Path | None = typer.Option(None, "--config", "-c"),
    as_json: bool = typer.Option(False, "--json", help="machine readable, for Grok Bot"),
):
    """One screen: desk alive?, every agent's last run, equity, risk and positions."""
    from .state import Blackboard

    s = load_settings(config)
    b = Blackboard(s.home)
    pid_file = b.state_dir / "desk.pid"
    alive = False
    if pid_file.exists():
        try:
            os.kill(int(pid_file.read_text()), 0)
            alive = True
        except (OSError, ValueError):
            alive = False
    beats, risk, exe = b.read("heartbeats", {}) or {}, b.read("risk", {}) or {}, b.read("execution", {}) or {}
    data = {
        "desk_running": alive,
        "killed": b.killed(),
        "equity": risk.get("equity"),
        "drawdown": risk.get("drawdown"),
        "day_pnl": risk.get("day_pnl"),
        "flags": risk.get("flags", []),
        "positions": exe.get("positions", {}),
        "agents": beats,
    }
    if as_json:
        print(json.dumps(data, indent=2, default=str))
        return
    console.print(Panel.fit(BANNER, border_style="cyan"))
    console.print(
        f"desk process: {'[green]RUNNING[/]' if alive else '[yellow]NOT RUNNING[/] (start: bash scripts/start.sh)'}"
        f"   kill switch: {'[red]ON[/] ' + str(data['killed']) if data['killed'] else '[green]off[/]'}"
    )
    if risk:
        console.print(
            f"equity [bold]${risk['equity']:,.0f}[/]  today {risk['day_pnl']:+.2%}  drawdown "
            f"{risk['drawdown']:.1%}  throttle {risk['throttle']:.2f}"
        )
    t = Table(title="Team")
    for c in ("agent", "status", "last run (UTC)", "summary"):
        t.add_column(c)
    for cls in ALL:
        h = beats.get(cls.name, {})
        st = h.get("status", "-")
        t.add_row(
            f"[{COLORS.get(cls.name, 'white')}]{cls.title}[/]",
            f"[{'green' if st == 'ok' else 'red'}]{st}[/]",
            (h.get("at") or "-")[:19].replace("T", " "),
            h.get("summary", "-"),
        )
    console.print(t)
    if data["positions"]:
        console.print("positions: " + ", ".join(f"{k} {v:g}" for k, v in data["positions"].items()))
    for f in data["flags"]:
        console.print(f"[red]flag[/] {f}")


@app.command()
def brief(
    config: Path | None = typer.Option(None, "--config", "-c"),
    fresh: bool = typer.Option(True, help="have the Chief of Staff write a new brief first"),
    raw: bool = typer.Option(False, help="print plain markdown (for Grok Bot to forward)"),
):
    """The Chief of Staff's brief: what happened, what needs your decision."""
    if fresh:
        out = _desk(config, verbose=False).tick("chief")
        md = out.get("markdown", "")
    else:
        md = (Path(load_settings(config).home) / "reports" / "latest-brief.md").read_text()
    print(md) if raw else console.print(Markdown(md))


@app.command()
def kill(
    reason: str = typer.Argument("manual kill", help="why"), config: Path | None = typer.Option(None, "--config", "-c")
):
    """Engage the kill switch: the next trade loop flattens everything and trading stops."""
    from .state import Blackboard

    Blackboard(load_settings(config).home).kill(reason)
    console.print(f"[red]KILL SWITCH ON[/]: {reason}. The Execution Trader will flatten on its next loop.")


@app.command()
def resume(config: Path | None = typer.Option(None, "--config", "-c")):
    """Release the kill switch (human decision only)."""
    from .state import Blackboard

    Blackboard(load_settings(config).home).resume()
    console.print("[green]Kill switch released.[/] Trading resumes on the next loop.")


@app.command()
def version():
    """Print the version."""
    console.print(__version__)


def main() -> None:  # pragma: no cover
    app()


if __name__ == "__main__":  # pragma: no cover
    main()
