$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $root "data\daemon.pid"

if (Test-Path $pidFile) {
    $pidText = (Get-Content $pidFile -Raw).Trim()
    if ($pidText -match '^\d+$') {
        $existingPid = [int]$pidText
        $existing = Get-Process -Id $existingPid -ErrorAction SilentlyContinue
        if ($existing) {
            Write-Output "Daemon ya esta corriendo (PID $existingPid)."
            exit 0
        }
    }
}

$python = Join-Path $root ".venv\Scripts\python.exe"
if (!(Test-Path $python)) {
    $python = "python"
}

$script = Join-Path $root "src\daemon_runner.py"
Start-Process -FilePath $python -ArgumentList "`"$script`"" -WorkingDirectory $root -WindowStyle Hidden
Write-Output "Daemon iniciado en segundo plano."
