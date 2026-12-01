#!/usr/bin/env bash
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  exec python3 app.py "$@"
elif command -v python >/dev/null 2>&1; then
  exec python app.py "$@"
else
  echo "[ERROR] Python 3 is required."
  exit 1
fi
