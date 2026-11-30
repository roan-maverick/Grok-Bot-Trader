"""Chief of Staff: the only agent that talks to the human. Turns every agent's state into one brief."""

from __future__ import annotations

from datetime import datetime

from ..state import iso
from .base import Agent

AGENT_ORDER = ["scout", "research", "validate", "portfolio", "risk", "execute"]


def _age(at: str | None, now: datetime) -> str:
    if not at:
        return "never"
    when = datetime.fromisoformat(at)
    mins = (now - when).total_seconds() / 60.0
    if mins < 120:
        return f"{mins:.0f}m ago"
    return f"{mins / 60:.1f}h ago" if mins < 48 * 60 else f"{when:%Y-%m-%d}"


class ChiefOfStaff(Agent):
    name = "chief"
    title = "Chief of Staff"
    mission = "Runs the team, checks every agent's work, briefs you twice a day."
    never = "Never messages the human for anything an agent can decide inside the rules."

    def run(self) -> dict:
        b, now = self.board, self.desk.now()
        beats = b.read("heartbeats", {}) or {}
        scout, research = b.read("scout", {}) or {}, b.read("research", {}) or {}
        val = b.read("validated", {}) or {}
        risk, exe = b.read("risk", {}) or {}, b.read("execution", {}) or {}
        today = iso(now)[:10]
        fills_today = [r for r in b.journal_rows() if r["time"][:10] == today]

        decisions = []
        if risk.get("killed"):
            decisions.append("Kill switch is ON. Review, then run `gbt resume` to restart trading.")
        decisions += [f for f in risk.get("flags", []) if f.startswith("HALT")]
        decisions += [
            f"{a} agent error: {beats[a]['summary']}" for a in AGENT_ORDER if beats.get(a, {}).get("status") == "error"
        ]
        if exe.get("reconcile_breaks"):
            decisions.append(f"Position breaks to check: {', '.join(exe['reconcile_breaks'])}")

        L = [f"# Desk Brief | {now:%Y-%m-%d %H:%M} UTC", ""]
        L += [
            f"**Equity** ${risk.get('equity', 0):,.0f} | **Today** {risk.get('day_pnl', 0):+.2%} | "
            f"**Drawdown** {risk.get('drawdown', 0):.1%} | **Risk throttle** {risk.get('throttle', 1):.2f}",
            "",
        ]
        L += (
            ["## Needs your decision", *(f"- {d}" for d in decisions)]
            if decisions
            else ["## Needs your decision", "- Nothing. The desk is running inside its rules."]
        )
        L += ["", "## Team", "| Agent | Status | Last run | Summary |", "|---|---|---|---|"]
        for a in AGENT_ORDER:
            h = beats.get(a, {})
            L.append(f"| {a} | {h.get('status', '-')} | {_age(h.get('at'), now)} | {h.get('summary', '-')} |")
        L += [
            "",
            "## Markets (Market Scout)",
            "| Market | Trend | Volatility | Hurst | RSI | 1M |",
            "|---|---|---|---|---|---|",
        ]
        for m in scout.get("markets", []):
            r1m = f"{m['ret_1m']:+.1%}" if isinstance(m.get("ret_1m"), (int, float)) else "-"
            L.append(
                f"| {m['symbol']} | {m.get('trend')} | {m.get('vol_regime')} | {m.get('hurst')} | "
                f"{m.get('rsi_14')} | {r1m} |"
            )
        L += [
            "",
            "## Research and validation",
            f"- Strategy Researcher: {research.get('tested', 0)} strategies tested, {research.get('winners', 0)} "
            f"passed the 7-test gate, {len(research.get('candidates', []))} candidates sent on",
            f"- Validator: {len(val.get('approved', []))} approved, {len(val.get('rejected', []))} rejected at "
            f"{self.desk.settings.validator.cost_multiplier:g}x costs",
        ]
        for rj in val.get("rejected", [])[:5]:
            L.append(f"  - rejected {rj['symbol']} {rj['name'][:60]}: {rj['reasons'][0]}")
        L += [
            "",
            "## Portfolio (Portfolio Manager + Risk Officer)",
            "| Market | Requested | Approved | Current |",
            "|---|---|---|---|",
        ]
        for sym, w in (risk.get("approved") or {}).items():
            L.append(
                f"| {sym} | {risk.get('requested', {}).get(sym, 0):+.1%} | {w:+.1%} | "
                f"{risk.get('current', {}).get(sym, 0):+.1%} |"
            )
        L += ["", f"## Trades today ({len(fills_today)})"]
        L += [
            f"- {r['side'].upper()} {float(r['qty']):.4f} {r['symbol']} @ {float(r['price']):,.2f} ({r['reason']})"
            for r in fills_today[-15:]
        ] or ["- None"]
        L += [
            "",
            "_Paper trading only. Strategies passed tests on past data; that is not a promise of future returns._",
        ]
        md = "\n".join(L) + "\n"
        path = b.reports_dir / f"brief-{now:%Y-%m-%d-%H%M}.md"
        path.write_text(md)
        (b.reports_dir / "latest-brief.md").write_text(md)
        b.write("chief", {"at": iso(now), "brief": str(path), "decisions": decisions})
        return {
            "summary": f"brief written, {len(decisions)} items need a decision",
            "brief": str(path),
            "decisions": decisions,
            "markdown": md,
        }
