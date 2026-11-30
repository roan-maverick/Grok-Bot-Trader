<p align="center">
  <img src="docs/assets/banner.svg" alt="Grok Bot Trader: a Chief of Staff and 6 AI agents running a 24/7 trading desk on Grok Bot's cloud computer" width="100%">
</p>

<p align="center">
  <a href="https://github.com/roan-maverick/grok-bot-trader/actions/workflows/ci.yml"><img src="https://github.com/roan-maverick/grok-bot-trader/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-338ced?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Grok%20Bot-ready-111111?logo=x&logoColor=white" alt="Grok Bot ready">
  <img src="https://img.shields.io/badge/agents-7-00a888" alt="7 agents">
  <img src="https://img.shields.io/badge/trading-paper%20by%20default-9887ef" alt="paper trading by default">
  <img src="https://img.shields.io/badge/license-MIT-e76624" alt="MIT license">
  <img src="https://img.shields.io/badge/PRs-welcome-0aac23" alt="PRs welcome">
</p>

<h3 align="center">Paste one line into Grok Bot. It clones this repo onto its own cloud computer<br>and runs a 7-agent trading desk 24/7, with your laptop closed.</h3>

<br>

> [!IMPORTANT]
> **The whole setup is one message to your Grok Bot:**
> ```text
> Clone https://github.com/roan-maverick/grok-bot-trader and follow GROKBOT.md
> ```
> Grok Bot installs everything, proves it works with a zero-key demo, asks you 3 questions,
> hires 6 specialist Bots, sets their routines and sends you your first brief.

<p align="center">
  <a href="#-the-team">The team</a> ·
  <a href="#-how-a-strategy-becomes-a-trade">How it works</a> ·
  <a href="#-see-it-run">See it run</a> ·
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-the-math">The math</a> ·
  <a href="#-safety-by-design">Safety</a> ·
  <a href="#-faq">FAQ</a>
</p>

---

## ⚡ What it does

|   |   |
|---|---|
| 🌙 **Researches overnight** | Every night at 02:00 UTC, 6 specialist sub-agents and an evolver pitch hundreds of strategies. Every one is backtested on years of data with fees and slippage. |
| 🧪 **Validates with real statistics** | Survivors are re-tested independently on fresh data at 1.5x costs: out-of-sample Sharpe, Deflated Sharpe Ratio, a drift z-score and a 3x-cost stress test. |
| ⚖️ **Sizes like a fund** | Correlated strategies are merged into one bet, weights follow inverse volatility, the portfolio is scaled to a 12% volatility target. |
| 🛡️ **Trades behind a risk wall** | A drawdown throttle, a 2% daily loss halt, a gross cap and a kill switch, all in plain code. It paper-trades every 15 minutes, 24/7. |

**Grok Bot gives it a home.** Its Bots share a persistent cloud computer with a browser, a filesystem and a terminal, they run routines on a schedule, and they work as a team under a Chief of Staff. This repo turns that into a trading desk.

---

## 👥 The team

<p align="center">
  <img src="docs/assets/architecture.svg" alt="You talk to the Chief of Staff, who runs six agents on Grok Bot's cloud computer: Market Scout, Strategy Researcher, Validator, Portfolio Manager, Risk Officer and Execution Trader, ending in a paper broker" width="100%">
</p>

| # | Agent | Runs | Its job | Its one "never" |
|:-:|---|---|---|---|
| ⭐ | **Chief of Staff** | 07:30 + 16:30 NY, hourly checks | Runs the team, checks every agent's work, briefs you twice a day | messages you for anything the rules can decide |
| 1 | **Market Scout** | every hour | Reads every chart: trend, volatility regime, Hurst exponent, fair value, RSI | recommends a trade |
| 2 | **Strategy Researcher** | nightly 02:00 UTC | 6 sub-agents + an evolver pitch strategies, the engine backtests and gates them | approves its own work |
| 3 | **Validator** | every 6 hours | Re-tests every candidate on fresh data at 1.5x costs | edits a strategy |
| 4 | **Portfolio Manager** | every 15 min | Correlation cap, inverse-vol weights, volatility target | sends an order |
| 5 | **Risk Officer** | every 15 min | Drawdown throttle, daily loss halt, gross cap, stale data, kill switch | loosens a limit |
| 6 | **Execution Trader** | every 15 min | Paper fills (sells first), journal, reconciliation | trades its own idea |

Each agent is a Grok Bot with a role card in [`bots/`](bots/) **and** a piece of code in [`src/grok_trader/agents/`](src/grok_trader/agents/). The code does the math. The Bot runs it, reads the result and reports in the team chat. All of them work **at the same time**: a long research run never blocks the trade loop.

---

## 🔁 How a strategy becomes a trade

```mermaid
flowchart TD
    S["🔭 Market Scout<br/>regimes"] --> R["🧠 Strategy Researcher<br/>hundreds of backtests"]
    R -->|"passed 7 tests"| V["🧪 Validator<br/>fresh data, 1.5x costs"]
    V -->|"approved"| P["⚖️ Portfolio Manager<br/>weights + signals"]
    V -.->|"rejected, logged"| X["🗑️ never traded"]
    P -->|"targets"| K["🛡️ Risk Officer<br/>hard limits"]
    K -->|"approved targets"| E["⚡ Execution Trader"]
    E --> B[("📒 Paper broker<br/>+ journal")]
    E --> C["⭐ Chief of Staff"]
    K --> C
    C -->|"2 briefs a day"| U(("🧑 You"))
```

Every arrow is a JSON file in `.desk/state/`. Nothing is hidden in a chat history: you can open any decision any agent made.

### A day on the desk

```mermaid
sequenceDiagram
    autonumber
    participant R as Researcher + Validator
    participant S as Market Scout
    participant T as Portfolio, Risk, Execution
    participant C as Chief of Staff
    participant U as You
    Note over R: 02:00 UTC night shift
    R->>R: hunt: hundreds of strategies backtested
    R->>R: Validator re-tests survivors at 1.5x costs
    loop every hour
        S->>S: read every market, flag regime changes
    end
    loop every 15 minutes, 24/7
        T->>T: signals, weights, risk limits, paper fills
    end
    C->>U: 07:30 New York: morning brief
    C->>U: 16:30 New York: close report
    U-->>C: "kill" (any time) stops all trading
```

---

## 🎬 See it run

`gbt demo` runs the **entire desk** on a synthetic market with **no API keys**. The Researcher only sees history up to a cut-off, then the desk paper-trades the next 252 bars one at a time, filling at the next open. Every replayed trade is out of sample.

<p align="center">
  <img src="docs/assets/demo.svg" alt="Terminal output of gbt demo: 565 strategies tested, 21 passed the gate, 3 approved by the Validator, 21 paper fills over a 252-bar replay" width="100%">
</p>

<p align="center">
  <img src="docs/assets/equity.svg" alt="Out-of-sample replay: the desk returned +6.3% with Sharpe 2.39 and 0.9% max drawdown; equal-weight buy and hold returned +16.8% with Sharpe 1.74 and 3.7% max drawdown" width="100%">
</p>

Read that chart honestly: buy & hold made **more money** in this rising synthetic market. The desk made less, with **far smaller drawdowns and a higher Sharpe ratio**, because it is only in the market when an approved strategy has a signal and the Risk Officer agrees. That is what this desk is built for. Synthetic data, paper only, not a forecast.

---

## 🚀 Quick start

### Option A: on Grok Bot (recommended)

1. Message your Grok Bot:
   ```text
   Clone https://github.com/roan-maverick/grok-bot-trader and follow GROKBOT.md
   ```
2. Answer its 3 questions: **markets**, **paper capital**, **research brain** (or just say "defaults").
3. That's it. You get a brief at 07:30 and 16:30 New York time. Reply **`status`** any time, or **`kill`** to stop all trading.

[`GROKBOT.md`](GROKBOT.md) is the exact playbook your Bot follows: install, doctor, demo, config, start, hire the team from [`bots/`](bots/), create the routines in [`routines/ROUTINES.md`](routines/ROUTINES.md), report.

### Option B: any Mac or Linux machine

```bash
git clone https://github.com/roan-maverick/grok-bot-trader.git && cd grok-bot-trader
bash scripts/setup.sh        # venv, install, doctor, zero-key demo
bash scripts/start.sh        # the desk is now running 24/7 in the background
source .venv/bin/activate && gbt status
```

### Give it an LLM brain (optional)

The default research brain is `offline`: built-in strategy templates, no key, fully deterministic. To let an LLM invent strategies, put your key in a `.env` file and pick a provider:

```bash
echo 'XAI_API_KEY=your-key' >> .env
gbt init --force --provider xai --model <your-grok-model-id>
```

Any provider supported by the [strategy engine](https://github.com/roan-maverick/ai-trading-strategy-agents) works: `xai`, `gemini`, `openai`, `anthropic`, `openrouter`, `groq`, `mistral`, `deepseek`, `together`, `ollama`, `lmstudio`.

---

## 📐 The math

Every number the desk acts on comes from code, never from a model's opinion.

<details open>
<summary><b>🧪 Validator: five checks, all must pass</b></summary>

| Check | Rule | Why |
|---|---|---|
| Trades | at least 20 | a few lucky trades prove nothing |
| Out-of-sample Sharpe | at least 0.5 on the last 30% of history | the part of the data no strategy was tuned on |
| Stress test | still profitable at 3x costs | edges that vanish with worse fills are not edges |
| Deflated Sharpe Ratio | at least 0.90 | corrects for how many strategies were tried (Bailey and López de Prado, 2014) |
| Drift z-score | at least -2 | today's Sharpe vs the research Sharpe, in standard errors (Lo, 2002) |

$$
z = \frac{SR_{\text{now}} - SR_{\text{research}}}{\sqrt{\left(1 + \tfrac{1}{2}SR_{\text{research}}^2\right) / T}}
$$
</details>

<details open>
<summary><b>⚖️ Portfolio Manager: from strategies to weights</b></summary>

1. **Correlation cap.** Strategies whose daily returns correlate above 0.7 are one bet; only the best scoring one is kept.
2. **Inverse volatility.** Calmer strategies get more weight: $w_i \propto 1/\sigma_i$.
3. **Volatility target.** Scale everything so the portfolio runs at 12% a year, capped at 30% per strategy and 35% per market:

$$
k = \frac{\sigma^{*}}{\sigma_p}, \qquad \sigma_p = \operatorname{std}\Big(\sum_i w_i\, r_i\Big)\sqrt{N_{\text{year}}}
$$

4. **Signals.** Each strategy's position for the next bar (long, flat, or short if allowed) times its weight is the target per market.
</details>

<details open>
<summary><b>🛡️ Risk Officer: hard limits</b></summary>

$$
m = \max\left(0,\; 1 - \frac{D}{D_{\max}}\right), \qquad D = 1 - \frac{E_t}{\max_{s \le t} E_s}
$$

Every target is multiplied by $m$. With $D_{\max} = 15\%$, a 7.5% drawdown halves every position, and at 15% the book is flattened and the kill switch engages.
</details>

---

## 🛡️ Safety by design

| Limit | Default | What happens |
|---|---|---|
| Broker | **paper** | built-in simulator or an Alpaca **paper** account. Live endpoints are not in the code |
| Drawdown | 15% from peak | linear throttle, then flatten + kill switch |
| Daily loss | 2% | reduce-only until tomorrow |
| Gross exposure | 1x equity | everything scaled down to fit |
| Stale data | 72 hours | no new risk on that market |
| Kill switch | `gbt kill` | next loop flattens everything; only `gbt resume` (a human) restarts |

The rules every Bot follows are written down in [`GROKBOT.md`](GROKBOT.md): paper only, never change risk limits, never print keys, never edit code to make a strategy pass, every number must come from a command.

---

## 🧰 Commands

| Command | What it does |
|---|---|
| `gbt demo` | the whole desk on a synthetic market, no keys |
| `gbt doctor` | checks Python, engine, config, data, broker, research brain |
| `gbt init` | writes `desk.yaml` (markets, capital, research brain) |
| `gbt run` | runs the desk 24/7, every agent on its own schedule (`--once` for one full cycle) |
| `gbt tick <agent>` | runs one agent now: `scout`, `research`, `validate`, `portfolio`, `risk`, `execute`, `chief`, `night`, `trade` |
| `gbt status` | desk alive?, every agent's last run, equity, flags (`--json` for Bots) |
| `gbt brief` | a fresh Chief of Staff brief (`--raw` for markdown) |
| `gbt kill "reason"` / `gbt resume` | kill switch on / off |

All settings live in one file: [`desk.example.yaml`](desk.example.yaml).

---

## 🗂️ Project structure

```text
grok-bot-trader/
├── GROKBOT.md               ← the playbook Grok Bot follows
├── bots/                    ← 7 role cards: Chief of Staff + 6 specialists
├── routines/ROUTINES.md     ← every Grok Bot routine, schedule and prompt
├── scripts/                 ← setup.sh · start.sh · stop.sh
├── desk.example.yaml        ← every setting, with comments
├── src/grok_trader/
│   ├── agents/              ← scout · researcher · validator · portfolio · risk · trader · chief
│   ├── broker/              ← paper simulator · Alpaca paper adapter
│   ├── desk.py              ← the team, shared data and broker
│   ├── supervisor.py        ← 24/7 schedules, agents in parallel threads
│   ├── state.py             ← the blackboard: JSON state, journal, events, kill switch
│   └── cli.py               ← the gbt command
├── tests/                   ← math, brokers, full desk, kill switch, CLI
└── docs/                    ← architecture notes and README images
```

---

## ❓ FAQ

<details>
<summary><b>Do I need Grok Bot?</b></summary>

No. Grok Bot is the easiest home for it because its Bots get an always-on cloud computer, routines and a team chat. The desk itself is a normal Python project: it runs on any Mac or Linux machine that stays on (Option B).
</details>

<details>
<summary><b>Does it trade real money?</b></summary>

No. It trades on a built-in paper broker, or on an Alpaca **paper** account if you add those keys. There is no live-trading code path. Going live is a human decision made outside this repo, only after weeks of clean paper results.
</details>

<details>
<summary><b>Will it make money?</b></summary>

Nobody can promise that. What it does is test hundreds of ideas a night, throw away the ones that only worked by luck, size the survivors with hard limits and show you every decision. Past performance in a backtest or a replay is not a forecast.
</details>

<details>
<summary><b>Does my laptop need to stay on?</b></summary>

Not on Grok Bot. The desk runs on Grok Bot's cloud computer, and the Chief of Staff's hourly health check restarts it if it ever stops.
</details>

<details>
<summary><b>Which markets and data?</b></summary>

Stocks, ETFs and crypto from Yahoo Finance by default (`SPY, QQQ, NVDA, BTC-USD, ETH-USD, SOL-USD`), Binance for crypto, or your own CSV files. Change them with `gbt init --symbols ...`.
</details>

<details>
<summary><b>How is this different from asking a chatbot for a strategy?</b></summary>

A chatbot proposes, tests and approves its own idea in one window, then forgets it. Here every job has its own agent, nothing is approved by the agent that produced it, every number comes from code, and the desk keeps running on a schedule.
</details>

---

## 🧱 Built on

The overnight hunt is powered by [**ai-trading-strategy-agents**](https://github.com/roan-maverick/ai-trading-strategy-agents): an LLM-agnostic swarm with a safe strategy language, a fast backtest engine and a 7-test robustness gate (in- and out-of-sample Sharpe, walk-forward, 2x costs, max drawdown, Deflated Sharpe).

## 🤝 Contributing

Issues and pull requests are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first: every change keeps the paper-only rule and comes with a test.

## 📄 License

[MIT](LICENSE).

> [!WARNING]
> **Not financial advice.** This is research and paper-trading software. Markets are risky, strategies that passed every test on past data can still lose money, and you are responsible for any decision to trade real capital.
