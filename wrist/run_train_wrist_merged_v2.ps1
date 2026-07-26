$ErrorActionPreference = "Stop"

$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot   = Split-Path -Parent $WristRoot
$Python    = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

# Step 1: build merged dataset (skip if already exists)
$DatasetPath = Join-Path $MedRoot "datasets\wrist_merged_v1\data.yaml"
if (Test-Path $DatasetPath) {
    Write-Host "[SKIP] wrist_merged_v1 already exists - skipping build step"
    Write-Host "       Delete $(Join-Path $MedRoot 'datasets\wrist_merged_v1') to rebuild"
} else {
    Write-Host "[BUILD] Building merged dataset..."
    & $Python (Join-Path $WristRoot "scripts\build_wrist_dataset_merged.py")
    if ($LASTEXITCODE -ne 0) { throw "Dataset build failed" }
    Write-Host "[BUILD] Done."
}

# Step 2: train
Write-Host "[TRAIN] Starting training..."
& $Python (Join-Path $WristRoot "scripts\train_wrist_merged_v2.py")
