@echo off
REM LinguaGrid desktop app: one window, the translation model runs inside this process. No server runs AI inference
REM (only pywebview's static file server on 127.0.0.1 serves the page). Works with the network cable pulled.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv is missing. Run setup.bat first.
  pause
  exit /b 1
)
if not exist "web\dist\index.html" (
  echo Building the web UI...
  pushd web
  call npm run build || (popd & pause & exit /b 1)
  popd
)
".venv\Scripts\python.exe" app_desktop.py %*
if errorlevel 1 pause
