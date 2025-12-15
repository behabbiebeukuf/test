@echo off
setlocal
cd /d %~dp0

echo [Setup v7] Creating .venv_v7 and installing deps...
echo NOTE: v7 (basic-pitch / tensorflow) often works best on Python 3.11.
echo If this fails on Python 3.12, install Python 3.11 and run setup_v7_py311.bat.
echo.

if exist ".venv_v7\Scripts\python.exe" (
  echo Found existing .venv_v7
) else (
  python -m venv .venv_v7
)

call .venv_v7\Scripts\activate.bat
python -m pip install -U pip wheel
python -m pip install -r v7\requirements.txt

echo.
echo [OK] v7 environment ready.
echo Next: run_gui.bat then select v7 mode.
pause
