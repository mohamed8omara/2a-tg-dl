@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1

if not exist ".venv\Scripts\python.exe" (
    echo Run run.bat first.
    pause
    exit /b 1
)

echo Updating yt-dlp (this fixes downloads when a site changes)...
".venv\Scripts\python.exe" -m pip install --quiet --upgrade yt-dlp
if errorlevel 1 (
    echo Update failed. Check your internet connection.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m bot --check
pause
