@echo off
chcp 65001 >nul
title Auto Typer by Cirwilius

echo.
echo ==========================================
echo   Auto Typer by Cirwilius
echo   100% GRATUITO E ILIMITADO
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en el PATH
    echo Por favor instala Python desde https://python.org
    pause
    exit /b 1
)

REM Check if dependencies are installed
python -c "import pynput, keyboard, pyperclip, pystray, PIL" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: No se pudieron instalar las dependencias
        pause
        exit /b 1
    )
    echo Dependencias instaladas correctamente.
    echo.
)

echo Iniciando Auto Typer...
echo.
python auto_typer.py

echo.
echo Auto Typer cerrado.
pause
