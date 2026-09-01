param(
    [Parameter(Mandatory=$true)][string]$Archive,
    [int]$Epochs = 20,
    [int]$ImageSize = 320,
    [int]$Batch = 8,
    [string]$Backbone = "densenet169",
    [switch]$Resume,
    [switch]$PreflightOnly,
    [switch]$AcknowledgeStanfordResearchTerms
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $AnatomyRoot
$Python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Trainer = Join-Path $AnatomyRoot "scripts\train_mura_v11_zip.py"
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "Bundled Python runtime is missing: $Python"
}
if (-not (Test-Path -LiteralPath $Archive -PathType Leaf)) {
    throw "MURA archive is missing: $Archive"
}

$Arguments = @(
    $Trainer,
    "--archive", (Resolve-Path -LiteralPath $Archive).Path,
    "--epochs", "$Epochs",
    "--image-size", "$ImageSize",
    "--batch", "$Batch",
    "--backbone", $Backbone
)
if ($Resume) { $Arguments += "--resume-latest" }
if ($PreflightOnly) { $Arguments += "--preflight-only" }
if ($AcknowledgeStanfordResearchTerms) { $Arguments += "--acknowledge-stanford-research-terms" }

& $Python @Arguments
if ($LASTEXITCODE -ne 0) {
    throw "MURA v1.1 training failed with exit code $LASTEXITCODE"
}
