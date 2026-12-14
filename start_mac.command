#!/usr/bin/env bash
cd "$(dirname "$0")"
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] python3 not found. Install Python 3.10+ and try again."
    exit 1
fi
if [ ! -d "venv" ]; then python3 -m venv venv; fi
source venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt || exit 1
cd backend
( sleep 3 && open http://localhost:8000 ) &
python -m uvicorn main:app --host 0.0.0.0 --port 8000
