param(
    [switch]$Resume
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "$MedRoot\venv\Scripts\python.exe"
$Arguments = @("$WristRoot\scripts\train_wrist_v6_group_clean.py")
if ($Resume) { $Arguments += "--resume" }
& $Python @Arguments
exit $LASTEXITCODE
