@echo off
chcp 65001 >nul
title Auto Typer by Cirwilius

echo.
echo ==========================================
echo   Auto Typer by Cirwilius
echo   100% FREE & UNLIMITED
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not installed or not in PATH
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

REM Check if dependencies are installed
python -c "import pynput, keyboard, pyperclip, pystray, PIL" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
    echo Dependencies installed successfully.
    echo.
)

echo Starting Auto Typer...
echo.
python auto_typer.py

echo.
echo Auto Typer closed.
pause