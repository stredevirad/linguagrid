#!/usr/bin/env sh
# Start LinguaGrid: API + web UI on http://0.0.0.0:8000 (works with no internet).
set -e
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
if [ ! -e "$PY" ]; then echo ".venv is missing. Run setup first: see README 'Setup'."; exit 1; fi
if [ ! -f web/dist/index.html ]; then
  echo "Building the web UI..."
  (cd web && npm run build)
fi
"$PY" scripts/show_urls.py 8000
exec "$PY" -m uvicorn server.app:app --host 0.0.0.0 --port 8000
