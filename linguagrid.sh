#!/usr/bin/env sh
# LinguaGrid desktop app: one window, the translation model runs inside this process; no inference server.
set -e
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
if [ ! -e "$PY" ]; then echo ".venv is missing. Run ./setup.sh first."; exit 1; fi
if [ ! -f web/dist/index.html ]; then
  echo "Building the web UI..."
  (cd web && npm run build)
fi
exec "$PY" app_desktop.py "$@"
