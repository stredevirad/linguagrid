@echo off
REM Start LinguaGrid: API + web UI on http://0.0.0.0:8000 (works with no internet).
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv is missing. Run setup first: see README "Setup".
  exit /b 1
)
if not exist "web\dist\index.html" (
  echo Building the web UI...
  pushd web
  call npm run build || (popd & exit /b 1)
  popd
)
".venv\Scripts\python.exe" scripts\show_urls.py 8000
".venv\Scripts\python.exe" -m uvicorn server.app:app --host 0.0.0.0 --port 8000
