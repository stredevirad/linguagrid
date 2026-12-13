@echo off
REM Phone demo: a STATIC file server on port 8000 (web/dist + data/phone-pack). It runs no translation and never
REM loads the model (allowed by the rules). Export the phone pack first (desktop app button, or the line below).
REM Then: adb reverse tcp:8000 tcp:8000  and open http://localhost:8000/m in Chrome on the phone.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv is missing. Run setup.bat first.
  exit /b 1
)
if not exist "data\phone-pack\pack.json" ".venv\Scripts\python.exe" scripts\export_phone_pack.py
".venv\Scripts\python.exe" scripts\serve_phone.py %*
