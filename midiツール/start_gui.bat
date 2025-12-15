@echo off
setlocal
cd /d "%~dp0"
REM --- FFmpeg DLL 探索 (Windows: torchcodec 対策) ---
if exist "ffmpeg\bin\ffmpeg.exe" (
  set "FFMPEG_BIN=%~dp0ffmpeg\bin"
) else (
  for /f "delims=" %%F in ('where ffmpeg 2^>nul') do (
    set "FFMPEG_EXE=%%F"
    goto :fffound
  )
  :fffound
  if not "%FFMPEG_EXE%"=="" (
    for %%D in ("%FFMPEG_EXE%") do set "FFMPEG_BIN=%%~dpD"
  )
)
if not "%FFMPEG_BIN%"=="" (
  set "PATH=%FFMPEG_BIN%;%PATH%"
)


REM Prefer v6 venv if present
if exist ".venv_v6\Scripts\python.exe" (
  ".venv_v6\Scripts\python.exe" "gui.py"
  exit /b %errorlevel%
)

echo [info] v6 環境がまだ無いようです。まず setup_v6.bat を実行します。
call "%~dp0setup_v6.bat"
if %errorlevel% neq 0 (
  echo.
  echo [error] setup に失敗しました。上のエラーをそのまま送ってください。
  pause
  exit /b 1
)

".venv_v6\Scripts\python.exe" "gui.py"
