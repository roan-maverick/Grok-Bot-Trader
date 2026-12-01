"""Draw docs/assets/architecture.svg (the team tree): python docs/assets/make_architecture.py"""

from __future__ import annotations

from pathlib import Path

OUT = Path(__file__).resolve().parent / "architecture.svg"
W, H = 1280, 640
BG, CARD, BORDER = "#ffffff", "#f6f8fa", "#d0d7de"
INK, MUTED, FAINT, ACCENT, ACCENT_BG = "#1f2328", "#59636e", "#8c959f", "#0969da", "#ddf4ff"

AGENTS = [
    ("Market", "Scout", "Reads every market", "every hour"),
    ("Strategy", "Researcher", "Hunts new strategies", "every night"),
    ("Validator", "", "Re-tests every winner", "every 6 hours"),
    ("Portfolio", "Manager", "Sizes the portfolio", "every 15 min"),
    ("Risk", "Officer", "Enforces hard limits", "every 15 min"),
    ("Execution", "Trader", "Places paper trades", "every 15 min"),
]

PAD, GAP = 40, 16
CW = (W - 2 * PAD - 5 * GAP) / 6
XS = [PAD + i * (CW + GAP) for i in range(6)]
MID = W / 2

o: list[str] = []
a = o.append


def t(x, y, s, cls, anchor="middle"):
    a(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{s}</text>')


a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
  'aria-label="You talk to the Chief of Staff, who runs six AI agents working at the same time, 24/7">')
a("<title>The desk: you, the Chief of Staff and six agents</title>")
a(f"""<style>
text {{ font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; fill: {INK}; }}
.big {{ font-size: 27px; font-weight: 700; }}
.mid {{ font-size: 16.5px; fill: {MUTED}; }}
.name {{ font-size: 22px; font-weight: 700; }}
.job {{ font-size: 15.5px; fill: {MUTED}; }}
.lab {{ font-size: 14.5px; fill: {MUTED}; }}
.pill {{ font-size: 14px; font-weight: 700; fill: {ACCENT}; }}
.num {{ font-size: 14px; font-weight: 700; fill: {FAINT}; letter-spacing: 1px; }}
.note {{ font-size: 17px; font-weight: 700; fill: {INK}; }}
</style>""")
a(f'<defs><marker id="a" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
  f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker></defs>')
a(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{BG}" stroke="{BORDER}"/>')

# You
a(f'<rect x="{MID - 120}" y="26" width="240" height="74" rx="37" fill="{BG}" stroke="{INK}" stroke-width="2"/>')
t(MID, 60, "You", "big")
t(MID, 85, "two briefs a day", "mid")

# You <-> Chief
a(f'<line x1="{MID}" y1="102" x2="{MID}" y2="150" stroke="{MUTED}" stroke-width="2" '
  'marker-start="url(#a)" marker-end="url(#a)"/>')
t(MID + 14, 131, "briefs  ·  status  ·  kill switch", "lab", "start")

# Chief of Staff
a(f'<rect x="{MID - 220}" y="154" width="440" height="88" rx="14" fill="{ACCENT_BG}" stroke="{ACCENT}" '
  'stroke-width="2"/>')
t(MID, 191, "Chief of Staff", "big")
t(MID, 220, "runs the team on Grok Bot's cloud computer", "mid")

# tree
ty = 274
a(f'<line x1="{MID}" y1="242" x2="{MID}" y2="{ty}" stroke="{MUTED}" stroke-width="2"/>')
a(f'<line x1="{XS[0] + CW / 2:.1f}" y1="{ty}" x2="{XS[-1] + CW / 2:.1f}" y2="{ty}" stroke="{MUTED}" '
  'stroke-width="2"/>')
for x in XS:
    a(f'<line x1="{x + CW / 2:.1f}" y1="{ty}" x2="{x + CW / 2:.1f}" y2="300" stroke="{MUTED}" '
      'stroke-width="2" marker-end="url(#a)"/>')

# agent cards
cy, ch = 304, 200
for i, ((n1, n2, job, when), x) in enumerate(zip(AGENTS, XS, strict=True)):
    a(f'<rect x="{x:.1f}" y="{cy}" width="{CW:.1f}" height="{ch}" rx="12" fill="{CARD}" stroke="{BORDER}" '
      'stroke-width="1.5"/>')
    t(x + CW / 2, cy + 32, f"0{i + 1}", "num")
    if n2:
        t(x + CW / 2, cy + 66, n1, "name")
        t(x + CW / 2, cy + 93, n2, "name")
    else:
        t(x + CW / 2, cy + 80, n1, "name")
    t(x + CW / 2, cy + 130, job, "job")
    pw = 136
    a(f'<rect x="{x + CW / 2 - pw / 2:.1f}" y="{cy + 150}" width="{pw}" height="32" rx="16" fill="{ACCENT_BG}"/>')
    t(x + CW / 2, cy + 171, when, "pill")

# "all at once" bracket
by = cy + ch + 24
x0, x1 = XS[0] + 8, XS[-1] + CW - 8
a(f'<path d="M{x0:.1f},{by - 10} L{x0:.1f},{by} L{x1:.1f},{by} L{x1:.1f},{by - 10}" fill="none" '
  f'stroke="{ACCENT}" stroke-width="2"/>')
a(f'<line x1="{MID}" y1="{by}" x2="{MID}" y2="{by + 12}" stroke="{ACCENT}" stroke-width="2"/>')
t(MID, by + 42, "6 agents working at the same time, 24/7, while your laptop is closed", "note")
t(MID, by + 68, "every agent has one job  ·  no agent approves its own work  ·  paper trading by default", "lab")
a("</svg>")

OUT.write_text("\n".join(o) + "\n")
print("wrote", OUT)
