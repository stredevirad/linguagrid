#!/usr/bin/env sh
# DEVELOPER TOOL ONLY - not part of the submitted app. The hackathon rules forbid a local server that runs AI
# inference; this FastAPI server (API + web UI on :8000, WITH the model) is for development, /docs and tests.
# The submitted app is ./linguagrid.sh (desktop window, engine in-process, no inference server).
set -e
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
if [ ! -e "$PY" ]; then echo ".venv is missing. Run ./setup.sh first."; exit 1; fi
if [ ! -f web/dist/index.html ]; then
  echo "Building the web UI..."
  (cd web && npm run build)
fi
"$PY" scripts/show_urls.py 8000
exec "$PY" -m uvicorn server.app:app --host 0.0.0.0 --port 8000
