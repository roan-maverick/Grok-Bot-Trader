"""Rebuild the README images from a real demo run: python docs/assets/make_assets.py

- docs/assets/demo.svg    terminal screenshot of `gbt demo`
- docs/assets/equity.svg  desk vs equal-weight buy & hold over the out-of-sample replay
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from atsa.data import generate_bars

from grok_trader.demo import DEMO_SYMBOLS, demo_settings

ASSETS = Path(__file__).resolve().parent
W, H = 1000, 440
L, R, T, B = 70, 190, 78, 56  # plot margins
SURFACE, INK, INK2, GRID, AXIS = "#191919", "#efefef", "#9c9c9c", "#2a2a2a", "#474747"
DESK, BENCH = "#338ced", "#e76624"  # validated: dark categorical slots 1 and 2
SUBTITLE = "Synthetic demo market · 252 daily bars the Researcher never saw · next-open fills · fees + slippage"


def run_demo_svg(home: Path) -> None:
    subprocess.run(["gbt", "demo", "--home", home.name, "--svg", str(ASSETS / "demo.svg")], check=True,
                   capture_output=True, cwd=home.parent)


def series(home: Path, replay: int = 252) -> tuple[np.ndarray, np.ndarray]:
    acct = json.loads((home / "state" / "account.json").read_text())
    desk = np.array([h["equity"] for h in acct["equity_history"]], dtype=float)[-replay:]
    desk = desk / demo_settings(home).execution.starting_cash
    seed = demo_settings(home).research.seed
    full = {s: generate_bars(s, seed=seed) for s in DEMO_SYMBOLS}
    n = len(full[DEMO_SYMBOLS[0]])
    cut = n - replay
    rets = np.mean([np.diff(full[s].close[cut - 1:]) / full[s].close[cut - 1:-1] for s in DEMO_SYMBOLS], axis=0)
    return desk, np.concatenate([[1.0], np.cumprod(1 + rets)])


def path(y: np.ndarray, lo: float, hi: float) -> tuple[str, float]:
    xs = L + np.arange(len(y)) * (W - L - R) / (len(y) - 1)
    ys = T + (hi - y) * (H - T - B) / (hi - lo)
    return "M" + " L".join(f"{x:.1f},{v:.1f}" for x, v in zip(xs, ys, strict=True)), ys[-1]


def equity_svg(desk: np.ndarray, bench: np.ndarray) -> str:
    def dd(e):
        return float(np.max(1 - e / np.maximum.accumulate(e)))

    def sr(e):
        r = np.diff(e) / e[:-1]
        return float(r.mean() / r.std() * np.sqrt(252))

    lo = min(desk.min(), bench.min()) - 0.01
    hi = max(desk.max(), bench.max()) + 0.01
    d_path, d_end = path(desk, lo, hi)
    b_path, b_end = path(bench, lo, hi)
    if abs(d_end - b_end) < 30:  # keep end labels apart
        d_end, b_end = (d_end + 16, b_end - 16) if d_end > b_end else (d_end - 16, b_end + 16)
    ticks = []
    step = 0.05
    v = np.ceil(lo / step) * step
    while v <= hi:
        y = T + (hi - v) * (H - T - B) / (hi - lo)
        ticks.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>'
                     f'<text x="{L - 10}" y="{y + 4:.1f}" text-anchor="end" class="t2">{(v - 1) * 100:+.0f}%</text>')
        v += step
    months = "".join(
        f'<text x="{L + i * (W - L - R) / 12:.1f}" y="{H - B + 22}" text-anchor="middle" class="t2">{i}</text>'
        for i in range(0, 13, 3))
    xe = W - R + 10
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"
 aria-label="Desk versus equal-weight buy and hold over a 252-bar out-of-sample paper replay">
<title>Desk vs buy and hold, out-of-sample paper replay</title>
<style>
 text {{ font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; }}
 .t1 {{ fill: {INK}; font-size: 18px; font-weight: 600; }}
 .t2 {{ fill: {INK2}; font-size: 12px; }}
 .lab {{ fill: {INK}; font-size: 13px; font-weight: 600; }}
</style>
<rect width="{W}" height="{H}" rx="14" fill="{SURFACE}"/>
<text x="{L}" y="34" class="t1">Out-of-sample paper replay: the desk vs equal-weight buy &amp; hold</text>
<text x="{L}" y="56" class="t2">{SUBTITLE}</text>
{''.join(ticks)}
<line x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}" stroke="{AXIS}" stroke-width="1"/>
{months}
<text x="{(L + W - R) / 2:.0f}" y="{H - 12}" text-anchor="middle" class="t2">months into the replay</text>
<path d="{b_path}" fill="none" stroke="{BENCH}" stroke-width="2" stroke-linejoin="round"/>
<path d="{d_path}" fill="none" stroke="{DESK}" stroke-width="2.5" stroke-linejoin="round"/>
<line x1="{xe}" x2="{xe + 14}" y1="{d_end:.1f}" y2="{d_end:.1f}" stroke="{DESK}" stroke-width="3"/>
<text x="{xe + 20}" y="{d_end + 4:.1f}" class="lab">Desk {(desk[-1] - 1) * 100:+.1f}%</text>
<text x="{xe + 20}" y="{d_end + 19:.1f}" class="t2">Sharpe {sr(desk):.2f} · DD {dd(desk) * 100:.1f}%</text>
<line x1="{xe}" x2="{xe + 14}" y1="{b_end:.1f}" y2="{b_end:.1f}" stroke="{BENCH}" stroke-width="3"/>
<text x="{xe + 20}" y="{b_end + 4:.1f}" class="lab">Buy &amp; hold {(bench[-1] - 1) * 100:+.1f}%</text>
<text x="{xe + 20}" y="{b_end + 19:.1f}" class="t2">Sharpe {sr(bench):.2f} · DD {dd(bench) * 100:.1f}%</text>
</svg>
"""


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp) / ".desk-demo"
        run_demo_svg(home)
        desk, bench = series(home)
        (ASSETS / "equity.svg").write_text(equity_svg(desk, bench))
    print("wrote", ASSETS / "demo.svg", "and", ASSETS / "equity.svg")


if __name__ == "__main__":
    main()
