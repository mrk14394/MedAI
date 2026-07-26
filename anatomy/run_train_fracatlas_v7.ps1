param(
    [switch]$Resume,
    [int]$Epochs = 100
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $RepoRoot "venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Training environment not found: $Python"
}
Set-Location -LiteralPath $RepoRoot
$Arguments = @("anatomy\scripts\train_fracatlas_v7.py", "--epochs", "$Epochs")
if ($Resume) { $Arguments += "--resume" }
& $Python @Arguments
exit $LASTEXITCODE
