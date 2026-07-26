param(
    [Parameter(Mandatory=$true)][int]$TrainingProcessId
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "$MedRoot\venv\Scripts\python.exe"
$RunDir = "$MedRoot\shared\runs\detect\wrist_v6_group_clean_yolo11s"
$Weights = "$RunDir\weights\best.pt"
$Results = "$RunDir\results.csv"
$Data = "$MedRoot\datasets\wrist_merged_v6_group_clean\data.yaml"

$Process = Get-Process -Id $TrainingProcessId -ErrorAction Stop
Write-Output "Waiting for Wrist v6 training process $TrainingProcessId"
$Process.WaitForExit()
$ExitCode = $Process.ExitCode
Write-Output "Training process exit code: $ExitCode"
if ($ExitCode -ne 0) {
    throw "Training failed; held-out evaluation was not started."
}
if (-not (Test-Path -LiteralPath $Weights) -or -not (Test-Path -LiteralPath $Results)) {
    throw "Training exited without best.pt or results.csv; held-out evaluation was not started."
}

& $Python "$WristRoot\scripts\evaluate_wrist_model.py" `
    --weights $Weights `
    --data $Data `
    --split test `
    --name v6_group_clean_test
if ($LASTEXITCODE -ne 0) {
    throw "Held-out Wrist v6 evaluation failed with exit code $LASTEXITCODE."
}
Write-Output "Held-out evaluation complete. Candidate remains inactive pending promotion review."
