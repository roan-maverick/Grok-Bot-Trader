#!/usr/bin/env bash
# Start the 24/7 desk in the background. Safe to run again: it does nothing if the desk is already running.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate
HOME_DIR=$(python -c 'from grok_trader.config import load_settings; print(load_settings().home)')
PID_FILE="$HOME_DIR/state/desk.pid"
mkdir -p "$HOME_DIR/logs"
if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "Desk already running (pid $(cat "$PID_FILE"))."
  exit 0
fi
nohup gbt run >> "$HOME_DIR/logs/desk.log" 2>&1 &
sleep 3
if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
  echo "DESK STARTED (pid $(cat "$PID_FILE")). Logs: $HOME_DIR/logs/desk.log"
else
  echo "Desk did not start. Last log lines:"; tail -n 30 "$HOME_DIR/logs/desk.log"; exit 1
fi
