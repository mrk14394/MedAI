param(
    [switch]$Resume
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "$MedRoot\venv\Scripts\python.exe"
Write-Warning "wrist v5 was rejected for source-identity leakage; this compatibility runner now launches v6."
$Arguments = @("$WristRoot\scripts\train_wrist_v6_group_clean.py")
if ($Resume) { $Arguments += "--resume" }
& $Python @Arguments
exit $LASTEXITCODE
