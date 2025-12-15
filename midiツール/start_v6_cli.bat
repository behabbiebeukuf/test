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


if not exist ".venv_v6\Scripts\python.exe" (
  echo [info] v6 環境が無いので setup_v6.bat を実行します...
  call "%~dp0setup_v6.bat"
  if %errorlevel% neq 0 (
    echo [error] setup failed.
    pause
    exit /b 1
  )
)

echo [run] v6 CLI (help)
".venv_v6\Scripts\python.exe" "v6\transcribe_v6.py" --help
pause
