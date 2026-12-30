#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
DEFAULT_PORT="$("$PYTHON_BIN" -c "import json; print(json.load(open('config.json')).get('port', 30045))" 2>/dev/null || echo 30045)"
PORT="${PORT:-$DEFAULT_PORT}"
PID_FILE="$APP_DIR/fadexhere.pid"
LOG_FILE="$APP_DIR/fadexhere.log"

if [ -f "$PID_FILE" ]; then
  OLD_PID="$(cat "$PID_FILE" || true)"
  if [ -n "$OLD_PID" ] && kill -0 "$OLD_PID" 2>/dev/null; then
    echo "FADExHERE is already running (PID $OLD_PID) on port $PORT."
    exit 0
  fi
fi

export PORT
nohup "$PYTHON_BIN" "$APP_DIR/app.py" >> "$LOG_FILE" 2>&1 &
NEW_PID=$!
echo "$NEW_PID" > "$PID_FILE"
echo "FADExHERE started in background (PID $NEW_PID) on port $PORT."
echo "Logs: tail -f $LOG_FILE"
