# Restarts the dev backend for simulations (owner testing mode, log files in scripts/sim/out). Usage: powershell -File scripts/sim/restart_backend.ps1
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'uvicorn|spawn_main' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep 2
$root = Resolve-Path "$PSScriptRoot\..\.."
Set-Location $root
$env:REVIEW_UNLOCK_ALL = "true"
Start-Process -WindowStyle Hidden -FilePath "C:\Users\User\AppData\Local\Python\bin\python.exe" -ArgumentList "-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000","--reload","--reload-include","*.json","--reload-dir","backend" -RedirectStandardOutput "scripts\sim\out\backend.out.log" -RedirectStandardError "scripts\sim\out\backend.log"
for ($i = 0; $i -lt 30; $i++) { Start-Sleep 1; try { if ((Invoke-WebRequest http://127.0.0.1:8000/api/avatar/time -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200) { "backend ready"; exit 0 } } catch {} }
"backend did not start"; exit 1
