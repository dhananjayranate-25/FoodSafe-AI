#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
VENV_PYTHON="$(pwd)/.venv/bin/python"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
if [ ! -f .venv/.dependencies_installed ]; then
  "$VENV_PYTHON" -m pip install -r requirements.txt
  touch .venv/.dependencies_installed
fi
"$VENV_PYTHON" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
