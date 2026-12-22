@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title 2A DL Bot
set PYTHONUTF8=1

rem ---------- find Python ----------
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo   Python is not installed.
    echo   Install it from https://www.python.org/downloads/  ^(tick "Add python.exe to PATH"^)
    echo   then run this file again.
    echo.
    pause
    exit /b 1
)

rem ---------- first run: virtual env ----------
if not exist ".venv\Scripts\python.exe" (
    echo Preparing the environment for the first time, this takes a minute...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo Could not create the virtual environment.
        pause
        exit /b 1
    )
)

set "PYEXE=.venv\Scripts\python.exe"

echo Checking libraries...
"%PYEXE%" -m pip install --quiet --upgrade pip
"%PYEXE%" -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo Could not install the libraries. Check your internet connection.
    pause
    exit /b 1
)

rem ---------- config ----------
if not exist "config.env" (
    copy "config.example.env" "config.env" >nul
    echo.
    echo   A settings file was created: config.env
    echo   Put your bot token after BOT_TOKEN= , save the file, then run run.bat again.
    echo.
    start "" notepad "config.env"
    pause
    exit /b 0
)

rem ---------- verify, then run ----------
"%PYEXE%" -m bot --check
if errorlevel 1 (
    echo.
    echo   Fix the problem above in config.env, then run run.bat again.
    echo.
    pause
    exit /b 1
)

echo.
echo Starting the bot. Keep this window open. Press Ctrl+C to stop.
echo.
"%PYEXE%" -m bot
echo.
echo The bot stopped.
pause
