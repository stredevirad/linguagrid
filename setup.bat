@echo off
REM ==========================================================================================================
REM LinguaGrid one-time setup (Windows 10/11). Needs internet ONCE (Python packages, npm packages, the model),
REM unless you pass --offline-models <folder> to copy the model from a USB stick / another copy.
REM Safe to run again: every step skips what is already done.
REM
REM   setup.bat                                   download everything
REM   setup.bat --offline-models D:\models      (folder holding the two indictrans2-*-ct2 folders)
REM   setup.bat --skip-verify                     skip the final offline check (saves 2-4 minutes)
REM
REM Needs: Python 3.11 (py launcher, uv, or python3.11 on PATH), Node.js 20+ with npm, ~8 GB free disk.
REM ==========================================================================================================
setlocal
cd /d "%~dp0"
set "OFFLINE_MODELS="
set "SKIP_VERIFY="
:args
if "%~1"=="" goto args_done
if /i "%~1"=="--offline-models" (set "OFFLINE_MODELS=%~2" & shift & shift & goto args)
if /i "%~1"=="--skip-verify" (set "SKIP_VERIFY=1" & shift & goto args)
echo Unknown option %1
exit /b 2
:args_done

echo.
echo [1/7] Python 3.11 virtual environment (.venv)
if exist ".venv\Scripts\python.exe" goto venv_ok
py -3.11 -c "import sys" >nul 2>&1
if not errorlevel 1 (
  py -3.11 -m venv .venv || goto fail
  goto venv_ok
)
where uv >nul 2>&1
if not errorlevel 1 (
  uv venv --seed --python 3.11 .venv || goto fail
  goto venv_ok
)
where python3.11 >nul 2>&1
if not errorlevel 1 (
  python3.11 -m venv .venv || goto fail
  goto venv_ok
)
echo Python 3.11 not found. Install it from https://www.python.org/downloads/ (3.11.x) or install uv, then re-run.
goto fail
:venv_ok
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info[:2] == (3, 11), sys.version" || (echo .venv is not Python 3.11: delete the .venv folder and re-run. & goto fail)
echo   .venv OK

echo.
echo [2/7] Python packages (pinned: requirements-lock.txt)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements-lock.txt || goto fail
echo   packages OK

echo.
echo [3/7] Web UI packages (npm ci) and build (web\dist)
where npm >nul 2>&1 || (echo Node.js/npm not found. Install Node.js 20 or newer from https://nodejs.org/ and re-run. & goto fail)
if not exist "web\node_modules\.package-lock.json" (
  pushd web
  call npm ci --no-audit --no-fund || (popd & goto fail)
  popd
)
if not exist "web\dist\index.html" (
  pushd web
  call npm run build || (popd & goto fail)
  popd
)
echo   web UI OK

echo.
echo [4/7] Translation models (IndicTrans2 200M en-indic + indic-en, ~1.7 GB, SHA-256 checked)
if defined OFFLINE_MODELS (
  ".venv\Scripts\python.exe" scripts\setup_models.py --offline-models "%OFFLINE_MODELS%" || goto fail
) else (
  ".venv\Scripts\python.exe" scripts\setup_models.py || goto fail
)

echo.
echo [5/7] Language packs (Malayalam, Hindi, Tamil) - first run only; removed packs stay removed
".venv\Scripts\python.exe" -m engine.packs install-defaults || goto fail

echo.
echo [6/7] Phase 1 sample data check (starter-kit templates and customers in sample_content\)
if not exist "sample_content\proposals\templates\annual_maintenance.json" (echo sample_content\proposals is missing & goto fail)
echo.
if defined SKIP_VERIFY (
  echo [7/7] Offline verification skipped (--skip-verify^)
) else (
  echo [7/7] Offline verification: the whole demo with the network blocked
  ".venv\Scripts\python.exe" scripts\verify_offline.py || goto fail
)

echo.
echo Setup complete. Start the app with LinguaGrid.bat  (works with Wi-Fi off).
exit /b 0

:fail
echo.
echo SETUP FAILED at the step above. Fix the message shown, then run setup.bat again (finished steps are skipped).
exit /b 1
