#!/usr/bin/env pwsh
# dev.ps1 - Start Speakaboo for development with ONE command.
#   powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
# Starts the backend (port 8000), then the Expo dev server. In the Expo window:
#   w = open in Chrome     |     scan the QR code with the Expo Go app = open on your phone
# The app finds the backend by itself (same address as Expo, port 8000), so there is nothing to type.
# Pass -Offline to run the backend with the built-in test providers (no AI keys needed).

param([switch]$Offline)

$repoRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Users\User\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

if ($Offline) { $env:TEST_MODE = "true" }
# Owner testing mode: every course day opens, and there are no daily limits or free-trial cut-offs. Remove this line to restore them.
$env:REVIEW_UNLOCK_ALL = "true"

Write-Host "Starting the backend on http://localhost:8000 ..." -ForegroundColor Cyan
$backend = Start-Process -FilePath $python `
    -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-include", "*.json", "--reload-dir", "backend" `
    -WorkingDirectory $repoRoot -PassThru -WindowStyle Minimized

try {
    Push-Location (Join-Path $repoRoot "app")
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing app dependencies (first run only) ..." -ForegroundColor Cyan
        npm install
    }
    Write-Host "Starting Expo. Press 'w' for Chrome, or scan the QR code with Expo Go." -ForegroundColor Cyan
    npx expo start --clear
} finally {
    Pop-Location
    if ($backend -and -not $backend.HasExited) {
        Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
        Write-Host "Backend stopped." -ForegroundColor DarkGray
    }
}
