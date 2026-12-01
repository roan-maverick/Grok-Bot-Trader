<p align="center">
  <img src="docs/assets/banner.svg" alt="Grok Bot Trader" width="100%">
</p>

<p align="center">
  <a href="https://github.com/roan-maverick/grok-bot-trader/actions/workflows/ci.yml"><img src="https://github.com/roan-maverick/grok-bot-trader/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-0969da" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Grok%20Bot-ready-1f2328" alt="Grok Bot ready">
  <img src="https://img.shields.io/badge/agents-7-0969da" alt="7 agents">
  <img src="https://img.shields.io/badge/trading-paper%20by%20default-1a7f37" alt="paper trading by default">
  <img src="https://img.shields.io/badge/license-MIT-59636e" alt="MIT license">
</p>

<p align="center">
  <b>A 7-agent AI trading desk that runs 24/7 on Grok Bot's own cloud computer.</b><br>
  Give the link to your Grok Bot. It installs the desk and hires the team and briefs you twice a day.
</p>

<br>

## Install in one message

Send this to your Grok Bot:

```text
Install https://github.com/roan-maverick/grok-bot-trader on your cloud computer. Follow GROKBOT.md and set up the 7-agent trading desk to run 24/7.
```

Grok Bot then works through [`GROKBOT.md`](GROKBOT.md) on its own:

| Step | What Grok Bot does |
|:-:|---|
| 1 | Clones the repo onto its cloud computer and installs everything |
| 2 | Runs a full demo of the desk to prove the machine works (no keys needed) |
| 3 | Asks you 3 questions: markets, paper capital, research model |
| 4 | Starts the desk as a 24/7 process |
| 5 | Creates 6 specialist Bots from [`bots/`](bots/) and sets their routines from [`routines/`](routines/ROUTINES.md) |
| 6 | Sends you your first brief |

After that you get a brief at 07:30 and 16:30 New York time. Reply `status` at any time, or `kill` to stop all trading.

<br>

## How it works

<p align="center">
  <img src="docs/assets/architecture.svg" alt="You talk to the Chief of Staff, who runs six agents working at the same time: Market Scout, Strategy Researcher, Validator, Portfolio Manager, Risk Officer and Execution Trader" width="100%">
</p>

You talk to one Bot, the **Chief of Staff**. It runs six specialist agents that work at the same time, each on its own schedule. A strategy only reaches the market after every agent in the chain has done its job:

| | Agent | Schedule | Responsibility | Never |
|:-:|---|---|---|---|
| 01 | **Market Scout** | every hour | Reads every market: trend, volatility regime, Hurst exponent, fair value, RSI | recommends a trade |
| 02 | **Strategy Researcher** | every night | Six sub-agents and an evolver generate strategies; each one is backtested with fees and slippage and must pass a 7-test gate | approves its own work |
| 03 | **Validator** | every 6 hours | Re-tests every winner on fresh data at 1.5x trading costs | edits a strategy |
| 04 | **Portfolio Manager** | every 15 min | Merges correlated strategies, weights by inverse volatility, targets 12% annual volatility | sends an order |
| 05 | **Risk Officer** | every 15 min | Drawdown throttle, 2% daily loss halt, exposure cap, kill switch | loosens a limit |
| 06 | **Execution Trader** | every 15 min | Places the approved trades on a paper account and logs every fill | trades its own idea |

Each agent is a Grok Bot with a role card in [`bots/`](bots/) plus Python code in [`src/grok_trader/agents/`](src/grok_trader/agents/). The code does the math; the Bot runs it and reports. Every decision is saved as a file in `.desk/`, so you can check exactly what any agent decided and why.

<br>

## Results from the demo

`gbt demo` runs the whole desk on a synthetic market, with no API keys. The Researcher only sees history up to a cut-off date. The desk then paper-trades the following 252 days one bar at a time, filling at the next open, so every trade in the replay is out of sample.

<p align="center">
  <img src="docs/assets/demo.svg" alt="gbt demo output: 565 strategies tested, 21 passed the gate, 3 approved by the Validator, 21 paper fills" width="100%">
</p>

<p align="center">
  <img src="docs/assets/equity.svg" alt="Out-of-sample replay: desk +6.3%, Sharpe 2.39, max drawdown 0.9%; buy and hold +16.8%, Sharpe 1.74, max drawdown 3.7%" width="100%">
</p>

| | Return | Sharpe | Max drawdown |
|---|--:|--:|--:|
| Desk | +6.3% | 2.39 | 0.9% |
| Equal-weight buy and hold | +16.8% | 1.74 | 3.7% |

Buy and hold made more money in this rising market. The desk made less, with a quarter of the drawdown and a higher Sharpe ratio, because it only holds a position when an approved strategy has a signal and the Risk Officer allows it. These results come from synthetic data on paper and are not a forecast.

<br>

## Quick start without Grok Bot

The desk is a standard Python project and runs on any Mac or Linux machine that stays on.

```bash
git clone https://github.com/roan-maverick/grok-bot-trader.git && cd grok-bot-trader
bash scripts/setup.sh        # install, demo, config, health check
bash scripts/start.sh        # start the desk 24/7 in the background
source .venv/bin/activate && gbt status
```

**Research model (optional).** By default the Researcher uses built-in strategy templates, so no key is needed. To let an LLM generate strategies, add a key to `.env` and choose a provider:

```bash
echo 'XAI_API_KEY=your-key' >> .env
gbt init --force --provider xai --model <model-id>
```

Supported: `xai`, `gemini`, `openai`, `anthropic`, `openrouter`, `groq`, `mistral`, `deepseek`, `together`, `ollama`, `lmstudio`.

<br>

## Methodology

<details>
<summary><b>Validator: five checks, all required</b></summary>

<br>

| Check | Requirement |
|---|---|
| Sample size | at least 20 trades |
| Out-of-sample Sharpe | at least 0.5 on the last 30% of history |
| Cost stress | still profitable at 3x trading costs |
| Deflated Sharpe Ratio | at least 0.90, correcting for the number of strategies tried (Bailey and López de Prado, 2014) |
| Drift | Sharpe today no more than 2 standard errors below the research Sharpe (Lo, 2002) |

$$
z = \frac{SR_{\text{now}} - SR_{\text{research}}}{\sqrt{\left(1 + \tfrac{1}{2}SR_{\text{research}}^2\right) / T}}
$$

</details>

<details>
<summary><b>Portfolio Manager: from strategies to target weights</b></summary>

<br>

1. Strategies whose returns correlate above 0.7 count as one bet. Only the best one is kept.
2. Weights are inversely proportional to volatility: $w_i \propto 1/\sigma_i$.
3. The portfolio is scaled to a 12% annual volatility target, capped at 30% per strategy and 35% per market.
4. Each strategy's signal for the next bar (long or flat) times its weight gives the target per market.

</details>

<details>
<summary><b>Risk Officer: hard limits</b></summary>

<br>

$$
m = \max\left(0,\; 1 - \frac{D}{D_{\max}}\right), \qquad D = 1 - \frac{E_t}{\max_{s \le t} E_s}
$$

Every target is multiplied by $m$. With $D_{\max} = 15\%$, a 7.5% drawdown halves every position. At 15% the book is closed and the kill switch turns on.

</details>

<br>

## Risk controls

| Control | Default | Action |
|---|---|---|
| Broker | paper | Built-in simulator or an Alpaca paper account. There is no live-trading code. |
| Drawdown | 15% from peak | Positions shrink linearly, then everything is closed |
| Daily loss | 2% | Only risk-reducing orders until the next day |
| Total exposure | 1x equity | All positions scaled down to fit |
| Stale data | 72 hours | No new positions in that market |
| Kill switch | `gbt kill` | The next loop closes everything. Only a human can run `gbt resume`. |

Every Bot also follows the rules in [`GROKBOT.md`](GROKBOT.md): paper only, never change risk limits, never print keys, never edit code to make a strategy pass, and every number must come from a command.

<br>

## Commands

| Command | Description |
|---|---|
| `gbt demo` | Run the whole desk on a synthetic market, no keys |
| `gbt doctor` | Check Python, engine, config, market data, broker and research model |
| `gbt init` | Write `desk.yaml`: markets, capital, research model |
| `gbt run` | Run the desk 24/7 (`--once` runs one full cycle) |
| `gbt tick <agent>` | Run one agent now: `scout`, `research`, `validate`, `portfolio`, `risk`, `execute`, `chief` |
| `gbt status` | Desk process, each agent's last run, equity and flags (`--json` for Bots) |
| `gbt brief` | Write and show a fresh brief (`--raw` for markdown) |
| `gbt kill` / `gbt resume` | Turn the kill switch on or off |

All settings are in one file, documented in [`desk.example.yaml`](desk.example.yaml).

<br>

## Repository layout

```text
grok-bot-trader/
├── GROKBOT.md             setup playbook Grok Bot follows
├── bots/                  role cards: Chief of Staff and 6 agents
├── routines/              Grok Bot routines with schedules and prompts
├── scripts/               setup.sh, start.sh, stop.sh
├── desk.example.yaml      every setting, with comments
├── src/grok_trader/
│   ├── agents/            the 7 agents
│   ├── broker/            paper simulator, Alpaca paper adapter
│   ├── supervisor.py      24/7 scheduler, agents run in parallel
│   ├── state.py           shared state, trade journal, kill switch
│   └── cli.py             the gbt command
├── tests/                 math, brokers, full desk run, kill switch, CLI
└── docs/                  architecture notes and images
```

<br>

## FAQ

<details>
<summary><b>Does it trade real money?</b></summary>
<br>
No. It trades on a built-in paper account, or on an Alpaca paper account if you add those keys. There is no live-trading code in this repository.
</details>

<details>
<summary><b>Does my computer need to stay on?</b></summary>
<br>
Not with Grok Bot. The desk runs on Grok Bot's cloud computer, and the Chief of Staff's hourly check restarts it if it ever stops.
</details>

<details>
<summary><b>Which markets does it support?</b></summary>
<br>
Stocks, ETFs and crypto from Yahoo Finance by default (SPY, QQQ, NVDA, BTC-USD, ETH-USD, SOL-USD), crypto from Binance, or your own CSV files.
</details>

<details>
<summary><b>Will it make money?</b></summary>
<br>
No one can promise that. The desk tests hundreds of ideas every night, discards those that only worked by luck, sizes the rest under hard limits and shows you every decision. Past results in a backtest or replay are not a forecast.
</details>

<details>
<summary><b>How is this different from asking a chatbot for a strategy?</b></summary>
<br>
A chatbot proposes, tests and approves its own idea in one conversation, then forgets it. Here each job has its own agent, no agent approves its own work, every number comes from code, and the desk keeps running on a schedule.
</details>

<br>

## Built on

Strategy research runs on [ai-trading-strategy-agents](https://github.com/roan-maverick/ai-trading-strategy-agents): an LLM-agnostic agent swarm with a safe strategy language, a fast backtester and a 7-test robustness gate.

## Contributing

Issues and pull requests are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md). Every change must keep the paper-only rule and include a test.

## License

[MIT](LICENSE)

> [!WARNING]
> Not financial advice. This is research and paper-trading software. Strategies that passed every test on past data can still lose money. Any decision to trade real capital is yours.
