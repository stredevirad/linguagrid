@echo off
REM ==========================================================================================================
REM DEVELOPER TOOL ONLY - not part of the submitted app.
REM The hackathon rules forbid a local server that runs AI inference. This starts the FastAPI server WITH the
REM model (API + web UI on http://0.0.0.0:8000) for development, API docs (/docs) and tests only.
REM The submitted app is LinguaGrid.bat (desktop window, engine in-process, no inference server).
REM ==========================================================================================================
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv is missing. Run setup.bat first.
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
