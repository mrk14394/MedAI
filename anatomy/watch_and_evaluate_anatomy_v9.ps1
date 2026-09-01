param(
    [Parameter(Mandatory=$true)][int]$TrainingProcessId,
    [Parameter(Mandatory=$true)][string]$RunDir,
    [int]$ImageSize = 768,
    [int]$Batch = 8,
    [string]$Device = "0"
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Evaluator = Join-Path $AnatomyRoot "scripts\evaluate_anatomy_multisource_v9.py"
$ResolvedRun = (Resolve-Path -LiteralPath $RunDir -ErrorAction Stop).Path
$ExpectedRoot = (Resolve-Path -LiteralPath (Join-Path (Split-Path -Parent $AnatomyRoot) "shared\runs\anatomy\fracture_detection\anatomy_multisource_v9_yolo") -ErrorAction Stop).Path
if (-not $ResolvedRun.StartsWith($ExpectedRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Run directory is outside the governed Anatomy v9 run family: $ResolvedRun"
}

$Process = [System.Diagnostics.Process]::GetProcessById($TrainingProcessId)
Write-Output "Waiting for Anatomy v9 training PID $TrainingProcessId"
$Process.WaitForExit()
$ExitCode = $Process.ExitCode
Write-Output "Training process exit code: $ExitCode"
if ($ExitCode -ne 0) {
    throw "Training failed; locked test cohorts were not opened."
}

$ManifestPath = Join-Path $ResolvedRun "provenance\run_manifest.json"
$Weights = Join-Path $ResolvedRun "checkpoints\best.pt"
if (-not (Test-Path -LiteralPath $ManifestPath -PathType Leaf)) {
    throw "Training manifest is missing: $ManifestPath"
}
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
if ($Manifest.status -ne "completed") {
    throw "Training did not reach completed status; locked test cohorts remain closed."
}
if (-not (Test-Path -LiteralPath $Weights -PathType Leaf)) {
    throw "Completed run has no governed best checkpoint: $Weights"
}

Write-Output "Training completed; opening each frozen source test cohort once."
& $Python $Evaluator `
    --run-dir $ResolvedRun `
    --imgsz "$ImageSize" `
    --batch "$Batch" `
    --device $Device
if ($LASTEXITCODE -ne 0) {
    throw "Locked Anatomy v9 evaluation failed with exit code $LASTEXITCODE"
}
Write-Output "Locked evaluation complete. Candidate remains inactive pending review."
