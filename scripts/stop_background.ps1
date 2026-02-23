$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $root "data\daemon.pid"

if (!(Test-Path $pidFile)) {
    Write-Output "No hay daemon activo (sin PID)."
    exit 0
}

$pidText = (Get-Content $pidFile -Raw).Trim()
if (!($pidText -match '^\d+$')) {
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    Write-Output "PID invalido. Limpieza realizada."
    exit 0
}

$pid = [int]$pidText
$proc = Get-Process -Id $pid -ErrorAction SilentlyContinue
if (!$proc) {
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    Write-Output "Proceso no existe. PID limpiado."
    exit 0
}

cmd /c "taskkill /PID $pid /T /F" | Out-Null
Start-Sleep -Seconds 1
if (Test-Path $pidFile) {
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
}
Write-Output "Daemon detenido."
