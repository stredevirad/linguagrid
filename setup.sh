#!/usr/bin/env sh
# LinguaGrid one-time setup (Linux / macOS / Git Bash). Needs internet ONCE, unless --offline-models <folder>.
# Safe to run again: every step skips what is already done.
#   ./setup.sh                                   download everything
#   ./setup.sh --offline-models /media/usb/models   (folder holding the two indictrans2-*-ct2 folders)
#   ./setup.sh --skip-verify
# Needs: Python 3.11 (python3.11, uv, or py -3.11), Node.js 20+ with npm, ~8 GB free disk.
# Note: the desktop window (pywebview) needs a GUI toolkit on Linux (GTK or Qt; see pywebview's docs). On Windows,
# use setup.bat.
set -e
cd "$(dirname "$0")"
OFFLINE_MODELS=""
SKIP_VERIFY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --offline-models) OFFLINE_MODELS="$2"; shift 2 ;;
    --skip-verify) SKIP_VERIFY=1; shift ;;
    *) echo "Unknown option $1"; exit 2 ;;
  esac
done
fail() { echo; echo "SETUP FAILED: $1. Fix it and run ./setup.sh again (finished steps are skipped)."; exit 1; }

echo "[1/7] Python 3.11 virtual environment (.venv)"
if [ ! -d .venv ]; then
  if command -v python3.11 >/dev/null 2>&1; then python3.11 -m venv .venv
  elif command -v uv >/dev/null 2>&1; then uv venv --seed --python 3.11 .venv
  elif command -v py >/dev/null 2>&1 && py -3.11 -c "" >/dev/null 2>&1; then py -3.11 -m venv .venv
  else fail "Python 3.11 not found (install python3.11 or uv)"; fi
fi
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
"$PY" -c "import sys; assert sys.version_info[:2] == (3, 11)" || fail ".venv is not Python 3.11 (delete .venv)"

echo "[2/7] Python packages"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) REQ=requirements-lock.txt ;;   # the lock was made on Windows
  *) REQ=requirements.txt ;;
esac
"$PY" -m pip install --disable-pip-version-check -q -r "$REQ" || fail "pip install"

echo "[3/7] Web UI packages and build"
command -v npm >/dev/null 2>&1 || fail "Node.js/npm not found (install Node.js 20+)"
[ -f web/node_modules/.package-lock.json ] || (cd web && npm ci --no-audit --no-fund) || fail "npm ci"
[ -f web/dist/index.html ] || (cd web && npm run build) || fail "npm run build"

echo "[4/7] Translation models (IndicTrans2 200M en-indic + indic-en, ~1.7 GB, SHA-256 checked)"
if [ -n "$OFFLINE_MODELS" ]; then "$PY" scripts/setup_models.py --offline-models "$OFFLINE_MODELS" || fail "model copy"
else "$PY" scripts/setup_models.py || fail "model download"; fi

echo "[5/7] Language packs (ml, hi, ta) - first run only"
"$PY" -m engine.packs install-defaults || fail "language packs"

echo "[6/7] Phase 1 sample data check"
test -f sample_content/proposals/templates/annual_maintenance.json || fail "sample_content/proposals missing"

if [ -n "$SKIP_VERIFY" ]; then echo "[7/7] Offline verification skipped"
else echo "[7/7] Offline verification"; "$PY" scripts/verify_offline.py || fail "verify_offline"; fi

echo; echo "Setup complete. Start the app with ./linguagrid.sh (works with Wi-Fi off)."
