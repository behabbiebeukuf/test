@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make_bundle.ps1" -Mode min -MaxKB 500
echo.
echo (Tip) full bundle: powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make_bundle.ps1" -Mode full -MaxKB 500
pause
