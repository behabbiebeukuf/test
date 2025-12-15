@echo off
setlocal
cd /d %~dp0

echo [Setup v7] Using Python 3.11 launcher (py -3.11)...

echo Checking Python 3.11...
py -3.11 -c "import sys; print(sys.version)" >nul 2>&1
if errorlevel 1 (
  echo.
  echo [ERROR] Python 3.11 not found via 'py -3.11'.
  echo Install Python 3.11 then re-run this script.
  pause
  exit /b 1
)

echo Creating .venv_v7 (Python 3.11)...
if exist ".venv_v7\Scripts\python.exe" (
  echo Found existing .venv_v7
) else (
  py -3.11 -m venv .venv_v7
)

call .venv_v7\Scripts\activate.bat
python -m pip install -U pip wheel
python -m pip install -r v7\requirements.txt

echo.
echo [OK] v7 environment ready (Python 3.11).
echo Next: run_gui.bat then select v7 mode.
pause
