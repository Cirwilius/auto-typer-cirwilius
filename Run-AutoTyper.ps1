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
Write-Host "   100% GRATUITO E ILIMITADO" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Python detectado: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ ERROR: Python no esta instalado o no esta en el PATH" -ForegroundColor Red
    Write-Host "  Por favor instala Python desde https://python.org" -ForegroundColor Yellow
    if (-not $NoPause) { Read-Host "Presione Enter para salir" }
    exit 1
}

# Check dependencies
$deps = @("pynput", "keyboard", "pyperclip", "pystray", "PIL")
$missing = @()

foreach ($dep in $deps) {
    try {
        python -c "import $dep" 2>$null
        Write-Host "✓ $dep" -ForegroundColor Green
    } catch {
        $missing += $dep
        Write-Host "✗ $dep (faltante)" -ForegroundColor Yellow
    }
}

if ($missing.Count -gt 0 -or $ForceInstall) {
    Write-Host "`nInstalando dependencias..." -ForegroundColor Cyan
    try {
        pip install -r requirements.txt
        Write-Host "✓ Dependencias instaladas correctamente" -ForegroundColor Green
    } catch {
        Write-Host "✗ ERROR: No se pudieron instalar las dependencias" -ForegroundColor Red
        if (-not $NoPause) { Read-Host "Presione Enter para salir" }
        exit 1
    }
}

Write-Host "`nIniciando Auto Typer..." -ForegroundColor Cyan
Write-Host ""

try {
    python auto_typer.py
} catch {
    Write-Host "`n✗ Error al ejecutar: $_" -ForegroundColor Red
    if (-not $NoPause) { Read-Host "Presione Enter para salir" }
    exit 1
}

Write-Host "`nAuto Typer cerrado." -ForegroundColor Gray
if (-not $NoPause) { Read-Host "Presione Enter para salir" }
