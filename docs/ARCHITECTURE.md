# Architecture

## Three layers

| Layer | Where | What it is |
|---|---|---|
| **Bots** | Grok Bot | 7 Bots with role cards ([`bots/`](../bots/)) and routines ([`routines/`](../routines/ROUTINES.md)). They run commands, read results and talk. |
| **Agents** | [`src/grok_trader/agents/`](../src/grok_trader/agents/) | 7 Python classes, one per role. They do the math and write one state file each. |
| **Engine** | [ai-trading-strategy-agents](https://github.com/roan-maverick/ai-trading-strategy-agents) | Strategy language, backtester and the 7-test gate used by the Researcher and Validator. |

A Bot never computes a number in its head. It runs `gbt tick <agent>` or reads `.desk/state/<agent>.json`.

## The blackboard

All agents share one folder (`.desk/` by default). Writes are atomic, so a Bot can read any file at any time.

| File | Written by | Read by |
|---|---|---|
| `state/scout.json` | Market Scout | Chief of Staff |
| `state/research.json` | Strategy Researcher | Validator, Chief |
| `state/validated.json` | Validator | Portfolio Manager, Chief |
| `state/portfolio.json` | Portfolio Manager | Risk Officer, Chief |
| `state/risk.json` | Risk Officer | Execution Trader, Chief |
| `state/execution.json` | Execution Trader | Chief |
| `state/account.json` | paper broker | Risk Officer, Execution Trader |
| `state/heartbeats.json` | every agent | Chief, `gbt status` |
| `state/KILL` | Risk Officer or a human | Risk Officer (every loop) |
| `journal.csv` | Execution Trader | Chief, you |
| `logs/events.jsonl` | every agent | Chief, you |
| `reports/latest-brief.md` | Chief of Staff | you |

## Schedules (the supervisor)

`gbt run` starts [`supervisor.py`](../src/grok_trader/supervisor.py): a loop that checks every schedule every
5 seconds and runs due jobs in a pool of 6 threads, so agents work in parallel.

| Job | Default | Agents |
|---|---|---|
| scout | every 60 min | Market Scout |
| night shift | 02:00 UTC daily (and right away on first start) | Strategy Researcher, then Validator |
| validate | every 6 hours | Validator |
| trade | every 15 min | Portfolio Manager, then Risk Officer, then Execution Trader (one at a time, under a lock) |
| chief | 07:30 and 16:30 New York | Chief of Staff |

A job never overlaps with itself. If the process dies, the Chief of Staff's hourly routine restarts it with
`bash scripts/start.sh`.

## No look-ahead

- The Researcher's engine fills at the next bar's open and charges fees and slippage on every change.
- In `gbt demo`, the Researcher only sees history up to a cut-off; the replay then trades bar by bar at the
  next open. Signals at bar *t* use only bars up to *t*.
- The Validator reloads data itself and never reuses the Researcher's numbers, except to measure drift.
