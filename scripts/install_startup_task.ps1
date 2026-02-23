$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$taskName = "FerrohomeDetector"
$startScript = Join-Path $root "scripts\start_background.ps1"

$taskCmd = "powershell.exe -ExecutionPolicy Bypass -File `"$startScript`""
schtasks /Create /TN $taskName /SC ONLOGON /RL HIGHEST /TR $taskCmd /F | Out-Null

Write-Output "Tarea '$taskName' creada para iniciar al iniciar sesion."
