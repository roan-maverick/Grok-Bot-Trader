# Grok Bot routines

The desk process (`bash scripts/start.sh`) already runs every agent on its own schedule, in parallel, on the
cloud computer. These Grok Bot routines are the team's **check-ins**: each Bot reads its agent's results,
reports in the Trading Desk chat, and restarts or alerts when something is wrong.

Create each routine for the Bot named, with the schedule and prompt exactly as written.

| # | Bot | Schedule | What it does |
|---|---|---|---|
| 1 | Chief of Staff | Daily 07:30 New York | Morning brief to the human |
| 2 | Chief of Staff | Daily 16:30 New York | Close report to the human |
| 3 | Chief of Staff | Every hour | Health check, restart the desk if it stopped |
| 4 | Chief of Staff | Sunday 18:00 New York | Weekly review |
| 5 | Market Scout | Every hour | Post regime changes with the X post that explains them |
| 6 | Strategy Researcher | Daily 02:30 UTC | Report the overnight hunt |
| 7 | Validator | Daily 03:00 UTC | Re-test candidates, report approvals and rejections |
| 8 | Portfolio Manager | Daily 13:00 UTC | Post target weights and merged duplicates |
| 9 | Risk Officer | Every 30 minutes | Alert on any limit, halt or kill switch |
| 10 | Execution Trader | Daily 16:15 New York | Post today's fills and reconciliation |

Every prompt starts in the repo folder: `cd grok-bot-trader && source .venv/bin/activate`.

---

### 1. Morning brief (Chief of Staff, daily 07:30 New York)
```
cd grok-bot-trader && source .venv/bin/activate && gbt brief --raw
Send me the brief. Start with "Needs your decision". Keep it under 25 lines. Every number must come from the brief.
```

### 2. Close report (Chief of Staff, daily 16:30 New York)
```
cd grok-bot-trader && source .venv/bin/activate && gbt brief --raw
Send me the close report: equity, today's P&L, drawdown, today's trades, and anything that needs my decision.
```

### 3. Health check (Chief of Staff, every hour)
```
cd grok-bot-trader && source .venv/bin/activate && gbt status --json
If desk_running is false, run: bash scripts/start.sh, then tell me it restarted.
If any agent status is "error", tell me which agent and the summary. Otherwise stay silent.
```

### 4. Weekly review (Chief of Staff, Sunday 18:00 New York)
```
cd grok-bot-trader && source .venv/bin/activate && gbt brief --raw
Also read .desk/logs/events.jsonl for the last 7 days and .desk/journal.csv.
Send me: equity change this week, strategies approved and rejected, every limit that fired, every fill.
Do not suggest loosening any risk limit.
```

### 5. Regime watch (Market Scout, every hour)
```
cd grok-bot-trader && source .venv/bin/activate && gbt tick scout
Read .desk/state/scout.json. For every line in "changes", post it in the Trading Desk chat and add the most
important X post from the last 6 hours that explains the move, with its link. If "changes" is empty, stay silent.
```

### 6. Hunt report (Strategy Researcher, daily 02:30 UTC)
```
cd grok-bot-trader && source .venv/bin/activate
Read .desk/state/research.json. Post: "Hunt done: X tested, Y passed the gate, Z candidates sent to the Validator."
If the file is older than 26 hours, run gbt tick research first and tell the Chief of Staff.
```

### 7. Validation (Validator, daily 03:00 UTC)
```
cd grok-bot-trader && source .venv/bin/activate && gbt tick validate
Read .desk/state/validated.json. Post "Validator: X approved, Y rejected" and the first reason for each rejection.
```

### 8. Portfolio (Portfolio Manager, daily 13:00 UTC)
```
cd grok-bot-trader && source .venv/bin/activate
Read .desk/state/portfolio.json. Post the target weight per market in one line and list merged duplicates.
```

### 9. Risk watch (Risk Officer, every 30 minutes)
```
cd grok-bot-trader && source .venv/bin/activate && gbt status --json
If "flags" is not empty or "killed" is set, alert the Chief of Staff with the exact text. Otherwise stay silent.
```

### 10. Fills (Execution Trader, daily 16:15 New York)
```
cd grok-bot-trader && source .venv/bin/activate
Read today's rows in .desk/journal.csv and "reconcile_breaks" in .desk/state/execution.json.
Post each fill in one line. If there are breaks, alert the Chief of Staff.
```

---

**If the desk process cannot stay running on this computer**, add these routines instead and the agents
will still work, just one tick at a time: Market Scout `gbt tick scout` hourly, Strategy Researcher
`gbt tick night` daily 02:00 UTC, Execution Trader `gbt tick trade` every 15 minutes (or as often as
routines allow), Chief of Staff `gbt brief --raw` at 07:30 and 16:30 New York.
