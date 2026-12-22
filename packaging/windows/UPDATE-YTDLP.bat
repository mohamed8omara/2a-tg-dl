@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
title 2A DL Bot - update yt-dlp

"%~dp0python\python.exe" "%~dp0update_ytdlp.py"
echo.
pause
