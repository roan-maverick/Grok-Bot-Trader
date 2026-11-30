#!/usr/bin/env bash
# One-command setup. Grok Bot runs this right after cloning, on its own cloud computer.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || {
  echo "Python 3.10+ is required. Install it, or run: PYTHON=python3.12 bash scripts/setup.sh"; exit 1; }

if [ ! -d .venv ]; then
  "$PY" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip --quiet
python -m pip install -e ".[dev]" --quiet

# 1) prove the machine can run the whole desk (synthetic market, no keys, no network)
gbt demo --home .desk-demo

# 2) write the real config and check this computer can reach market data
[ -f desk.yaml ] || gbt init
echo
if gbt doctor; then
  echo "SETUP COMPLETE. Start the desk with: bash scripts/start.sh"
else
  echo "SETUP COMPLETE WITH WARNINGS: fix the FAIL lines above (see GROKBOT.md, Step 3), then run: gbt doctor"
fi
