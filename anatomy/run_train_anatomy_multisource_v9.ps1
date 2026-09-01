param(
    [int]$Epochs = 100,
    [int]$ImageSize = 768,
    [int]$Batch = 8,
    [string]$Device = "0",
    [switch]$Resume,
    [switch]$PreflightOnly,
    [switch]$SkipEvaluation
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $AnatomyRoot
$Python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Dataset = Join-Path $MedRoot "datasets\anatomy_multisource_v9_yolo"
$Builder = Join-Path $AnatomyRoot "scripts\build_anatomy_multisource_v9.py"
$Trainer = Join-Path $AnatomyRoot "scripts\train_anatomy_multisource_v9.py"
$Evaluator = Join-Path $AnatomyRoot "scripts\evaluate_anatomy_multisource_v9.py"
$RunFamily = Join-Path $MedRoot "shared\runs\anatomy\fracture_detection\anatomy_multisource_v9_yolo"

if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Bundled Python runtime is missing: $Python"
}

if (-not (Test-Path -LiteralPath (Join-Path $Dataset "build_audit.json") -PathType Leaf)) {
    Write-Output "[build] Creating hardlinked FracAtlas + GRAZ train/validation dataset"
    & $Python $Builder
    if ($LASTEXITCODE -ne 0) {
        throw "Anatomy v9 dataset build failed with exit code $LASTEXITCODE"
    }
}

$Arguments = @(
    $Trainer,
    "--epochs", "$Epochs",
    "--imgsz", "$ImageSize",
    "--batch", "$Batch",
    "--device", $Device
)
if ($Resume) { $Arguments += "--resume-latest" }
if ($PreflightOnly) { $Arguments += "--preflight-only" }

& $Python @Arguments
if ($LASTEXITCODE -ne 0) {
    throw "Anatomy v9 training failed with exit code $LASTEXITCODE"
}
if ($PreflightOnly -or $SkipEvaluation) {
    exit 0
}

$LatestRun = Get-ChildItem -LiteralPath $RunFamily -Directory |
    Sort-Object Name -Descending |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName "checkpoints\best.pt") -PathType Leaf } |
    Select-Object -First 1
if (-not $LatestRun) {
    throw "Training completed without a governed best checkpoint under $RunFamily"
}
Write-Output "[evaluate] Running the locked FracAtlas and GRAZ test cohorts once"
& $Python $Evaluator --run-dir $LatestRun.FullName --imgsz "$ImageSize" --batch "$Batch" --device $Device
if ($LASTEXITCODE -ne 0) {
    throw "Anatomy v9 locked evaluation failed with exit code $LASTEXITCODE"
}
Write-Output "[complete] Candidate remains inactive pending gate and clinician review."
