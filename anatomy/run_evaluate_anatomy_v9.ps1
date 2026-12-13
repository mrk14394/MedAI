param(
    [Parameter(Mandatory=$true)][string]$RunDir,
    [int]$ImageSize = 768,
    [int]$Batch = 8,
    [string]$Device = '0',
    [string]$OperatingPointJson
)
$ErrorActionPreference = 'Stop'
$evaluationPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$evaluationScript = Join-Path $PSScriptRoot 'scripts\evaluate_anatomy_multisource_v9.py'
$evaluationRun = (Resolve-Path -LiteralPath $RunDir).Path
$evaluationFamily = (Resolve-Path -LiteralPath (Join-Path (Split-Path $PSScriptRoot -Parent) 'shared\runs\anatomy\fracture_detection\anatomy_multisource_v9_yolo')).Path
if (-not $evaluationRun.StartsWith($evaluationFamily + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Run is outside the governed Anatomy v9 run family.'
}
$evaluationRoot = Join-Path $evaluationRun 'evaluation'
if ((Test-Path -LiteralPath $evaluationRoot) -and @(Get-ChildItem -LiteralPath $evaluationRoot -Force).Count) {
    throw 'Evaluation directory is nonempty. Preserve and audit the previous attempt before explicitly retrying.'
}
$evaluationManifest = Get-Content -LiteralPath (Join-Path $evaluationRun 'provenance\run_manifest.json') -Raw | ConvertFrom-Json
if ($evaluationManifest.status -ne 'completed') { throw 'Training is not complete.' }
$env:PYTHONIOENCODING = 'utf-8'
if (-not $OperatingPointJson) {
    $selectionStarted = [DateTime]::UtcNow
    & $evaluationPython -u $evaluationScript --run-dir $evaluationRun --imgsz $ImageSize --batch $Batch --device $Device --validation-only
    if ($LASTEXITCODE -ne 0) { throw "Validation preflight failed: $LASTEXITCODE. Locked tests were not opened." }
    $selectionCandidates = @(Get-ChildItem -LiteralPath (Join-Path $evaluationRun 'validation_preflight') -Directory |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'operating_point.json') } |
        ForEach-Object { Get-Item -LiteralPath (Join-Path $_.FullName 'operating_point.json') } |
        Where-Object { $_.LastWriteTimeUtc -ge $selectionStarted } |
        Sort-Object LastWriteTimeUtc -Descending)
    if ($selectionCandidates.Count -ne 1) { throw 'Expected exactly one new complete-validation operating point.' }
    $OperatingPointJson = $selectionCandidates[0].FullName
}
Write-Output "[locked-test] Validation-frozen operating point: $OperatingPointJson"
& $evaluationPython -u $evaluationScript --run-dir $evaluationRun --imgsz $ImageSize --batch $Batch --device $Device --operating-point-json $OperatingPointJson
if ($LASTEXITCODE -ne 0) { throw "Locked test failed technically: $LASTEXITCODE. Preserve its output before any retry." }
Write-Output '[complete] Evaluation finished. No model has been promoted or enabled for clinical use.'
