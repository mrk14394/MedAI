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
$Best = Join-Path $RunDir "weights\best.pt"
$Results = Join-Path $RunDir "results.csv"
if (-not (Test-Path -LiteralPath $Best) -or -not (Test-Path -LiteralPath $Results)) {
    throw "Training ended without best.pt or results.csv"
}
$Rows = @(Import-Csv -LiteralPath $Results)
if ($Rows.Count -lt 1 -or -not $Rows[-1].epoch) {
    throw "Training results.csv has no completed epoch"
}
Write-Output "Training evidence present: $($Rows.Count) completed epoch rows; last epoch $($Rows[-1].epoch)"
& $Python (Join-Path $RepoRoot "anatomy\scripts\evaluate_fracatlas_v7.py") --weights $Best --device 0
if ($LASTEXITCODE -ne 0) {
    throw "FracAtlas held-out evaluation failed with exit code $LASTEXITCODE"
}
Write-Output "Held-out evaluation finished; candidate remains inactive pending expert review."
