@echo off
setlocal ENABLEDELAYEDEXPANSION
cd /d "%~dp0"

echo [setup] v6 environment (.venv_v6)
echo.

set "PY_CMD="

REM Prefer Python 3.11 if available, otherwise 3.12/3.x
py -3.11 -c "import sys" >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=py -3.11"
) else (
  py -3.12 -c "import sys" >nul 2>nul
  if %errorlevel%==0 (
    set "PY_CMD=py -3.12"
  ) else (
    py -3 -c "import sys" >nul 2>nul
    if %errorlevel%==0 (
      set "PY_CMD=py -3"
    ) else (
      python -c "import sys" >nul 2>nul
      if %errorlevel%==0 (
        set "PY_CMD=python"
      ) else (
        echo [error] Python が見つかりません。Python をインストールしてください。
        echo 参考: https://www.python.org/downloads/
        pause
        exit /b 1
      )
    )
  )
)

echo Using: %PY_CMD%
echo.

if exist ".venv_v6\Scripts\python.exe" (
  echo Existing .venv_v6 found. Reusing it.
) else (
  %PY_CMD% -m venv .venv_v6
  if %errorlevel% neq 0 (
    echo [error] venv 作成に失敗しました。
    pause
    exit /b 1
  )
)

echo.
echo [pip] upgrade pip...
".venv_v6\Scripts\python.exe" -m pip install -U pip setuptools wheel
if %errorlevel% neq 0 goto :fail

echo.
echo [pip] install requirements (v6)...
".venv_v6\Scripts\python.exe" -m pip install -r "v6\requirements.txt"
if %errorlevel% neq 0 goto :fail

echo.
echo [ok] v6 setup complete!
echo Next: start_gui.bat を実行してください。
pause
exit /b 0

:fail
echo.
echo [error] 依存関係のインストールに失敗しました。
echo - ネット接続が必要です
echo - Proxy/セキュリティソフトがブロックしている場合があります
pause
exit /b 1
