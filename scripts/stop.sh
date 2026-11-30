#!/usr/bin/env bash
# Stop the desk gracefully (it finishes the agent it is running, then exits).
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate
HOME_DIR=$(python -c 'from grok_trader.config import load_settings; print(load_settings().home)')
PID_FILE="$HOME_DIR/state/desk.pid"
PID=$(cat "$PID_FILE" 2>/dev/null || true)
if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
  kill "$PID" && echo "Stop signal sent to pid $PID. The desk exits after the agent it is running."
else
  echo "Desk is not running."
fi
