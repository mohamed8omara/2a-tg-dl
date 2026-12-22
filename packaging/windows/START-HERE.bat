@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONDONTWRITEBYTECODE=1
title 2A DL Bot

"%~dp0python\python.exe" "%~dp0start.py"
if errorlevel 1 (
    echo.
    echo ------------------------------------------------------------
    echo   لو ظهرت رسالة خطأ انجليزي فوق ومش عارف تحلها،
    echo   ابعت صورة الشاشة دي ومحمد هيشوفها.
    echo ------------------------------------------------------------
)
echo.
pause
