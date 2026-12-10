<# 
.SYNOPSIS
    Auto Typer by Cirwilius Launcher - PowerShell Version
.DESCRIPTION
    Launcher script for Auto Typer by Cirwilius with automatic dependency management
#>

param(
    [switch]$ForceInstall,
    [switch]$NoPause
)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   Auto Typer by Cirwilius" -ForegroundColor Cyan
Write-Host "   100% FREE & UNLIMITED" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python detected: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ ERROR: Python not installed or not in PATH" -ForegroundColor Red
    Write-Host "  Please install Python from https://python.org" -ForegroundColor Yellow
    if (-not $NoPause) { Read-Host "Press Enter to exit" }
    exit 1
}

# Check dependencies
$deps = @("pynput", "keyboard", "pyperclip", "pystray", "PIL", "pytesseract", "cv2", "mss")
$missing = @()

foreach ($dep in $deps) {
    try {
        python -c "import $dep" 2>$null
        Write-Host "✓ $dep" -ForegroundColor Green
    } catch {
        $missing += $dep
        Write-Host "✗ $dep (missing)" -ForegroundColor Yellow
    }
}

if ($missing.Count -gt 0 -or $ForceInstall) {
    Write-Host "`nInstalling Python dependencies..." -ForegroundColor Cyan
    try {
        pip install -r requirements.txt
        Write-Host "✓ Python dependencies installed successfully" -ForegroundColor Green
    } catch {
        Write-Host "✗ ERROR: Failed to install dependencies" -ForegroundColor Red
        if (-not $NoPause) { Read-Host "Press Enter to exit" }
        exit 1
    }
}

# Check for Tesseract OCR executable
try {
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
} catch {
    Write-Host "`n⚠ Could not verify Tesseract OCR" -ForegroundColor Yellow
}

Write-Host "`nStarting Auto Typer..." -ForegroundColor Cyan
Write-Host ""

try {
    python auto_typer.py
} catch {
    Write-Host "`n✗ Execution error: $_" -ForegroundColor Red
    if (-not $NoPause) { Read-Host "Press Enter to exit" }
    exit 1
}

Write-Host "`nAuto Typer closed." -ForegroundColor Gray
if (-not $NoPause) { Read-Host "Press Enter to exit" }