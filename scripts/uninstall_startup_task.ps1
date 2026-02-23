$ErrorActionPreference = "Stop"
$taskName = "FerrohomeDetector"
schtasks /Delete /TN $taskName /F | Out-Null
Write-Output "Tarea '$taskName' eliminada."
