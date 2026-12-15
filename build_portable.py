#!/usr/bin/env python3
"""
Build script for Auto Typer by Cirwilius - Creates portable executable
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def build_portable():
    """Build portable executable using PyInstaller"""
    
    # Get project root
    project_root = Path(__file__).parent.absolute()
    print(f"Building from: {project_root}")
    
    # PyInstaller arguments (invoke via current interpreter so it works even if Scripts/ is not on PATH)
    pyinstaller_args = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",                    # Single executable
        "--windowed",                   # No console window (GUI app)
        "--name=AutoTyperByCirwilius",  # Executable name
        "--icon=icon.ico",              # Application icon
        "--add-data=icon.ico;.",        # Include icon
        "--add-data=README.md;.",       # Include README
        "--hidden-import=pynput.keyboard._win32",
        "--hidden-import=pynput.mouse._win32",
        "--hidden-import=keyboard._win32",
        "--hidden-import=pystray._win32",
        "--hidden-import=PIL._tkinter_finder",
        "--hidden-import=pytesseract",
        "--hidden-import=cv2",
        "--hidden-import=mss",
        "--clean",                      # Clean cache
        "--noconfirm",                  # Overwrite without asking
        "auto_typer.py",                # Main script
    ]
    
    print("Running PyInstaller...")
    print(" ".join(pyinstaller_args))
    
    try:
        result = subprocess.run(pyinstaller_args, cwd=project_root, check=True, capture_output=True, text=True)
        print("Build successful!")
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Build failed with exit code {e.returncode}")
        print(e.stdout)
        print(e.stderr)
        return False
    
    # Create portable package
    dist_dir = project_root / "dist"
    portable_dir = project_root / "AutoTyperByCirwilius_Portable"
    
    if portable_dir.exists():
        shutil.rmtree(portable_dir)
    portable_dir.mkdir()
    
    # Copy executable
    exe_src = dist_dir / "AutoTyperByCirwilius.exe"
    exe_dst = portable_dir / "AutoTyperByCirwilius.exe"
    shutil.copy2(exe_src, exe_dst)
    
    # Copy README
    shutil.copy2(project_root / "README.md", portable_dir / "README.md")
    
    # Create portable config marker (empty file signals portable mode)
    (portable_dir / "portable_mode").touch()
    
    # Create empty settings file (will be created on first run)
    # This is optional - app will create it on first run
    
    # Create launch batch file
    bat_content = """@echo off
chcp 65001 >nul
title Auto Typer by Cirwilius - Portable

echo.
echo ==========================================
echo   Auto Typer by Cirwilius - Portable
echo   100%% FREE & UNLIMITED
echo ==========================================
echo.

REM Check for Tesseract OCR
if not exist "%~dp0tesseract" (
    echo.
    echo NOTE: OCR requires Tesseract OCR installed separately.
    echo Download from: https://github.com/UB-Mannheim/tesseract/wiki
    echo Or run: winget install UB-Mannheim.TesseractOCR
    echo.
)

echo Starting Auto Typer...
echo.
AutoTyperByCirwilius.exe

echo.
echo Auto Typer closed.
pause
"""
    (portable_dir / "Run_Portable.bat").write_text(bat_content, encoding='utf-8')
    
    # Create PowerShell launcher
    ps1_content = r"""<# 
.SYNOPSIS
    Auto Typer by Cirwilius - Portable Launcher
.DESCRIPTION
    Launcher script for portable version with dependency checks
#>

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   Auto Typer by Cirwilius - Portable" -ForegroundColor Cyan
Write-Host "   100% FREE & UNLIMITED" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check for Tesseract
$tesseractPath = "C:\Program Files\Tesseract-OCR\tesseract.exe"
if (-not (Test-Path $tesseractPath)) {
    $tesseractPath = "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
}
if (-not (Test-Path $tesseractPath)) {
    Write-Host "`n⚠ OCR requires Tesseract OCR installed separately:" -ForegroundColor Yellow
    Write-Host "   winget install UB-Mannheim.TesseractOCR" -ForegroundColor Cyan
    Write-Host "   Or download from: https://github.com/UB-Mannheim/tesseract/wiki" -ForegroundColor Cyan
} else {
    Write-Host "✓ Tesseract OCR detected: $tesseractPath" -ForegroundColor Green
}

Write-Host "`nStarting Auto Typer..." -ForegroundColor Cyan
Write-Host ""

try {
    & ".\AutoTyperByCirwilius.exe"
} catch {
    Write-Host "`n✗ Execution error: $_" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "`nAuto Typer closed." -ForegroundColor Gray
Read-Host "Press Enter to exit"
"""
    (portable_dir / "Run_Portable.ps1").write_text(ps1_content, encoding='utf-8')
    
    print(f"\nPortable package created at: {portable_dir}")
    print("Contents:")
    for item in portable_dir.iterdir():
        size = item.stat().st_size
        print(f"  {item.name} ({size:,} bytes)")
    
    # Create zip archive
    zip_path = project_root / "AutoTyperByCirwilius_Portable.zip"
    shutil.make_archive(str(project_root / "AutoTyperByCirwilius_Portable"), 'zip', portable_dir)
    print(f"\nZip archive created: {zip_path}")
    
    return True

if __name__ == "__main__":
    success = build_portable()
    if success:
        print("\n Portable build completed successfully!")
        sys.exit(0)
    else:
        print("\n Build failed!")
        sys.exit(1)