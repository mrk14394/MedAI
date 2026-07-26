param(
    [Parameter(Mandatory=$true)][int]$TrainingProcessId
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $RepoRoot "venv\Scripts\python.exe"
$RunDir = Join-Path $RepoRoot "shared\runs\detect\fracatlas_v7_yolo11s"
$Process = Get-Process -Id $TrainingProcessId -ErrorAction Stop
Write-Output "Waiting for FracAtlas training process $TrainingProcessId"
$Process.WaitForExit()
if ($Process.ExitCode -ne 0) {
    throw "FracAtlas training failed with exit code $($Process.ExitCode)"
}
$Best = Join-Path $RunDir "weights\best.pt"
if (-not (Test-Path -LiteralPath $Best)) {
    throw "Training ended without best.pt"
}
& $Python (Join-Path $RepoRoot "anatomy\scripts\evaluate_fracatlas_v7.py") --weights $Best --device 0
if ($LASTEXITCODE -ne 0) {
    throw "FracAtlas held-out evaluation failed with exit code $LASTEXITCODE"
}
Write-Output "Held-out evaluation finished; candidate remains inactive pending expert review."
