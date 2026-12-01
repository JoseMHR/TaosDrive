#!/usr/bin/env bash
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  exec python3 app.py
elif command -v python >/dev/null 2>&1; then
  exec python app.py
else
  echo "[ERROR] No se encontro Python 3 en el sistema."
  read -r -p "Pulsa Enter para salir..."
  exit 1
fi
