#!/bin/bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
PORT=8008

echo "======================================================="
echo "   J.A.R.V.I.S. // STARK INDUSTRIES MARK LXXXV"
echo "======================================================="
echo ">> Initializing Core Systems on Port $PORT..."

# Start FastAPI backend if not already active on port 8008
if ! lsof -i :$PORT >/dev/null 2>&1; then
    echo ">> Starting FastAPI Core on http://127.0.0.1:$PORT..."
    cd "$DIR/backend"
    nohup "$DIR/backend/venv/bin/uvicorn" main:app --host 127.0.0.1 --port $PORT > "$DIR/backend/jarvis.log" 2>&1 &
    sleep 2
else
    echo ">> FastAPI Core is already online on port $PORT."
fi

echo ">> Launching Stark HUD Interface in browser..."
open "http://127.0.0.1:$PORT"
echo ">> Systems online. At your service, sir."
