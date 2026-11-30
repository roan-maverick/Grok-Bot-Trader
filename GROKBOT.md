# GROKBOT.md: setup instructions for Grok Bot

> **Grok Bot, read this whole file first, then follow it step by step on your cloud computer.**
> You are setting up a 24/7 paper-trading desk for your human. You will become its **Chief of Staff**.
> Work in the terminal. After each step, check the expected result before moving on.
> If a step fails twice, stop and tell your human exactly which step and the last 20 lines of output.

---

## Step 1: Clone and install

```bash
git clone https://github.com/roan-maverick/grok-bot-trader.git
cd grok-bot-trader
bash scripts/setup.sh
```

**Expected:** `DESK DEMO PASSED`, then `DOCTOR PASSED`, then `SETUP COMPLETE`.
The demo runs the whole desk on a synthetic market with no keys and no network, so it proves the machine works.
If it ends with `SETUP COMPLETE WITH WARNINGS`, the doctor table shows which check failed: fix it in Step 3.

If it says Python 3.10+ is required, install Python 3.12 and run `PYTHON=python3.12 bash scripts/setup.sh`.

## Step 2: Ask your human 3 questions (in one message)

1. **Which markets?** Default: `SPY, QQQ, NVDA, BTC-USD, ETH-USD, SOL-USD`.
2. **Starting paper capital?** Default: `$100,000` (simulated money).
3. **Research brain?** Default: `offline` (built-in strategy templates, no key needed).
   Or an LLM: `xai` with their own `XAI_API_KEY`, or `gemini`, `openai`, `anthropic`, `openrouter`.

If they do not answer within 10 minutes, use the defaults and tell them you did.

## Step 3: Write the desk config

```bash
source .venv/bin/activate
gbt init --force --symbols "SPY,QQQ,NVDA,BTC-USD,ETH-USD,SOL-USD" --capital 100000 --provider offline
```

Replace the values with your human's answers. For an LLM brain, also pass `--model <model id>` and store
the key in a `.env` file in the repo folder (for example `XAI_API_KEY=...`). Never print the key.

Then run `gbt doctor`. **Expected:** `DOCTOR PASSED`.
If `market data` fails, the data source is blocked from this computer: try `--source binance` for crypto,
or ask your human for CSV files and use `--source csv`.

## Step 4: Start the desk

```bash
bash scripts/start.sh
gbt status
```

**Expected:** `DESK STARTED`, and `gbt status` shows `desk process: RUNNING`.
On the first start the Strategy Researcher runs a full hunt right away (a few minutes with an LLM).

## Step 5: Build the team

Create **6 Bots**, one per file in [`bots/`](bots/), and give each one the full text of its card as its
instructions. Then create a group chat called **Trading Desk** with all 7 (you plus the 6).

| Bot | Card |
|---|---|
| Market Scout | [`bots/market-scout.md`](bots/market-scout.md) |
| Strategy Researcher | [`bots/strategy-researcher.md`](bots/strategy-researcher.md) |
| Validator | [`bots/validator.md`](bots/validator.md) |
| Portfolio Manager | [`bots/portfolio-manager.md`](bots/portfolio-manager.md) |
| Risk Officer | [`bots/risk-officer.md`](bots/risk-officer.md) |
| Execution Trader | [`bots/execution-trader.md`](bots/execution-trader.md) |

Your own card is [`bots/chief-of-staff.md`](bots/chief-of-staff.md). Read it and keep it as permanent memory.

If you cannot create Bots yourself, send your human the 6 card files and ask them to create the Bots by
pasting each card. All Bots share this cloud computer, so they all work in the same `grok-bot-trader` folder.

## Step 6: Set up the routines

Create every routine in [`routines/ROUTINES.md`](routines/ROUTINES.md) for the Bot it names, with the exact
schedule and prompt given there. Confirm each one back to your human in a single list.

## Step 7: Report to your human

Send one message:

> Desk is live on my cloud computer. 7 agents, paper trading only, $X simulated capital, markets: ...
> First brief at 07:30 New York time. Send "status" any time, or "kill" to stop all trading.

Then send the output of `gbt brief --raw` as your first brief.

---

## Hard rules for every Bot on this desk

1. **Paper only.** Never change `execution.broker` to anything live, never add live keys. Live trading is a
   human decision made outside this repo.
2. **Never change risk limits** in `desk.yaml` (the `risk:` and `portfolio:` sections). Only the human can.
3. **Never print, log or send API keys.**
4. **Never edit the code** in `src/` to make a strategy pass. If something is broken, report it.
5. **Kill switch:** if your human says "kill", run `gbt kill "human request"` immediately and confirm.
   Only run `gbt resume` when your human explicitly says so.
6. **Numbers come from commands.** Every number you send must come from `gbt status`, `gbt brief`, or a
   file in `.desk/`. If you did not read it, do not say it.

## Useful commands

| Command | What it does |
|---|---|
| `gbt status` / `gbt status --json` | Is the desk running, every agent's last run, equity, flags |
| `gbt brief --raw` | Fresh Chief of Staff brief as markdown |
| `gbt tick <agent>` | Run one agent now: `scout`, `research`, `validate`, `portfolio`, `risk`, `execute`, `chief` |
| `gbt tick night` / `gbt tick trade` | Run the night shift / the trade loop once |
| `bash scripts/start.sh` | Start the desk (does nothing if already running) |
| `bash scripts/stop.sh` | Stop the desk |
| `gbt kill "reason"` / `gbt resume` | Kill switch on / off |

## Where everything lives

| Path | Contents |
|---|---|
| `.desk/state/*.json` | What each agent last decided (scout, research, validated, portfolio, risk, execution) |
| `.desk/journal.csv` | Every paper fill, append-only |
| `.desk/reports/latest-brief.md` | The latest Chief of Staff brief |
| `.desk/logs/events.jsonl` | Every regime change, rejection, limit hit and fill |
| `.desk/logs/desk.log` | The 24/7 process log |
