param(
    [string]$ZipPath = 'D:\Medical dataset\01_QUICK_START_BASELINES\MRI for Brain tumor with Bounding Boxed.zip',
    [string]$OutputRoot = 'D:\MedAI_Datasets\prepared\brain_bbox_negative_converted'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

if (-not (Test-Path -LiteralPath $ZipPath)) {
    throw "Zip not found: $ZipPath"
}

$finalOutput = $OutputRoot
if (Test-Path -LiteralPath $finalOutput) {
    $stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
    $finalOutput = "${OutputRoot}_$stamp"
}

New-Item -ItemType Directory -Path $finalOutput -Force | Out-Null
[System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $finalOutput)

$trainNoTumorLabels = Join-Path $finalOutput 'Train\No Tumor\labels'
$valNoTumorLabels = Join-Path $finalOutput 'Val\No Tumor\labels'
$labelDirs = @($trainNoTumorLabels, $valNoTumorLabels)

$totalConverted = 0
foreach ($dir in $labelDirs) {
    if (-not (Test-Path -LiteralPath $dir)) {
        throw "Expected label directory missing: $dir"
    }
    $files = Get-ChildItem -LiteralPath $dir -File -Filter *.txt
    foreach ($file in $files) {
        Set-Content -LiteralPath $file.FullName -Value '' -Encoding ascii
        $totalConverted++
    }
}

$pituitaryDirs = @(
    (Join-Path $finalOutput 'Train\Pituitary\labels'),
    (Join-Path $finalOutput 'Val\Pituitary\labels')
)
$pituitaryRemapped = 0
foreach ($dir in $pituitaryDirs) {
    if (-not (Test-Path -LiteralPath $dir)) {
        continue
    }
    $files = Get-ChildItem -LiteralPath $dir -File -Filter *.txt
    foreach ($file in $files) {
        $raw = Get-Content -LiteralPath $file.FullName -Raw
        if ($raw -match '(^|\r?\n)3\s') {
            $updated = [regex]::Replace($raw, '(^|\r?\n)3(?=\s)', '${1}2')
            Set-Content -LiteralPath $file.FullName -Value $updated -Encoding ascii
            $pituitaryRemapped++
        }
    }
}

$dataYaml = @"
path: $finalOutput
train: Train
val: Val
nc: 3
names:
  0: Glioma
  1: Meningioma
  2: Pituitary
"@
Set-Content -LiteralPath (Join-Path $finalOutput 'data.yaml') -Value $dataYaml -Encoding UTF8

$sourceNote = @"
# Source Note

Prepared from:
`$ZipPath = $ZipPath

Purpose:
Convert the original boxed `No Tumor` class into true negative images for MedAI detector training.

Changes made:
- kept all images unchanged
- replaced all label contents under `Train/No Tumor/labels/` with empty files
- replaced all label contents under `Val/No Tumor/labels/` with empty files
- remapped `Pituitary` labels from class `3` to class `2` for the 3-class detector branch
- retained the positive lesion boxes otherwise unchanged
- wrote a MedAI-specific `data.yaml` with 3 detector classes: Glioma, Meningioma, Pituitary

Converted No Tumor label files:
$totalConverted

Remapped Pituitary label files:
$pituitaryRemapped

Important:
This is a MedAI-prepared detector branch and not the original dataset definition.
"@
Set-Content -LiteralPath (Join-Path $finalOutput 'source_note.md') -Value $sourceNote -Encoding UTF8

$summary = [PSCustomObject]@{
    OutputPath = $finalOutput
    ConvertedNoTumorLabelFiles = $totalConverted
    RemappedPituitaryLabelFiles = $pituitaryRemapped
    TrainNoTumorLabelDir = $trainNoTumorLabels
    ValNoTumorLabelDir = $valNoTumorLabels
}
$summary | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $finalOutput 'conversion_summary.json') -Encoding UTF8

Write-Output "Prepared dataset created at: $finalOutput"
Write-Output "Converted No Tumor label files: $totalConverted"
Write-Output "Remapped Pituitary label files: $pituitaryRemapped"
