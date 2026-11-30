# Contributing

Thanks for helping. A few rules keep the desk safe and the code simple.

## Ground rules
1. **Paper only.** No pull request may add a live-trading endpoint or a way for an agent to reach one.
2. **Agents keep one job.** A new feature goes into the agent that owns it. No agent approves its own work.
3. **Numbers come from code.** Anything an agent acts on must be computed and written to `.desk/state/`.
4. **Every change has a test.** Run the suite before you open a PR.

## Develop
```bash
git clone https://github.com/roan-maverick/grok-bot-trader.git && cd grok-bot-trader
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest            # full suite, includes a complete desk run on synthetic data
ruff check src tests
gbt demo          # end-to-end check, no keys
```

## Regenerate the README images
```bash
python docs/assets/make_assets.py   # demo.svg + equity.svg from a real demo run
```

## Pull requests
Keep them small, explain the why, and include the `gbt demo` result table if you touched an agent.
