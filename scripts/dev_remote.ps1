#!/usr/bin/env pwsh
# dev_remote.ps1 - Use Speakaboo on a phone that is NOT on your Wi-Fi.
#   powershell -ExecutionPolicy Bypass -File scripts/dev_remote.ps1
# 1) starts the backend (if it is not already running on :8000)
# 2) opens a free Cloudflare quick tunnel to it (public https address, changes every run)
# 3) starts Expo with --tunnel and points the app at that address; scan the QR code in Expo Go
# The tunnel is PUBLIC while this runs: share the address only with people you trust. Close this window to stop it.
# Needs: winget install Cloudflare.cloudflared

$repoRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Users\User\AppData\Local\Python\bin\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$cf = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
if (-not (Test-Path $cf)) { $cf = (Get-Command cloudflared -ErrorAction Stop).Source }

$env:REVIEW_UNLOCK_ALL = "true"
$backend = $null
if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) {
    Write-Host "Starting the backend on :8000 ..." -ForegroundColor Cyan
    $backend = Start-Process -FilePath $python -WorkingDirectory $repoRoot -PassThru -WindowStyle Minimized `
        -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"
    Start-Sleep 6
}

$log = Join-Path $env:TEMP "speakaboo_tunnel.log"
$tunnel = $null
$url = $env:SPEAKABOO_TUNNEL_URL   # set this to reuse a tunnel that is already running
# Cloudflare sometimes answers "429" when asked for a free tunnel too often; wait and try again.
for ($try = 1; $try -le 5 -and -not $url; $try++) {
    Remove-Item $log -ErrorAction SilentlyContinue
    $tunnel = Start-Process -FilePath $cf -ArgumentList "tunnel", "--url", "http://localhost:8000", "--logfile", $log -PassThru -WindowStyle Hidden
    for ($i = 0; $i -lt 25 -and -not $url -and -not $tunnel.HasExited; $i++) {
        Start-Sleep 1
        if (Test-Path $log) {
            $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
            if ($m) { $url = $m.Matches[0].Value }
        }
    }
    if (-not $url) {
        Write-Host "Tunnel attempt $try failed (Cloudflare is rate-limiting free tunnels); waiting 30 s ..." -ForegroundColor Yellow
        if (-not $tunnel.HasExited) { Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue }
        $tunnel = $null
        if ($try -lt 5) { Start-Sleep 30 }
    }
}
if (-not $url) { Write-Host "No tunnel after 5 tries; see $log. Try again in a few minutes." -ForegroundColor Red; exit 1 }

Write-Host "Backend is public at $url" -ForegroundColor Green
$env:EXPO_PUBLIC_API_URL = $url
try {
    Push-Location (Join-Path $repoRoot "app")
    npx expo start --tunnel --clear
} finally {
    Pop-Location
    if ($tunnel -and -not $tunnel.HasExited) { Stop-Process -Id $tunnel.Id -Force -ErrorAction SilentlyContinue }
    if ($backend -and -not $backend.HasExited) { Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "Tunnel and backend stopped." -ForegroundColor DarkGray
}
