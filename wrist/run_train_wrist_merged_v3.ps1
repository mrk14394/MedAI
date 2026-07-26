$ErrorActionPreference = "Stop"

$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot   = Split-Path -Parent $WristRoot
$Python    = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

# Step 1: build merged dataset v2 (skip if already exists)
$DatasetPath = Join-Path $MedRoot "datasets\wrist_merged_v2\data.yaml"
if (Test-Path $DatasetPath) {
    Write-Host "[SKIP] wrist_merged_v2 already exists - skipping build step"
    Write-Host ("       Delete " + (Join-Path $MedRoot "datasets\wrist_merged_v2") + " to rebuild")
} else {
    Write-Host "[BUILD] Building merged dataset v2 (includes GRAZPEDWRI-DX)..."
    & $Python (Join-Path $WristRoot "scripts\build_wrist_dataset_merged_v2.py")
    if ($LASTEXITCODE -ne 0) { throw "Dataset build failed" }
    Write-Host "[BUILD] Done."
}

# Step 2: train
Write-Host "[TRAIN] Starting training wrist_merged_v3..."
& $Python (Join-Path $WristRoot "scripts\train_wrist_merged_v3.py")
