param(
    [switch]$SkipSmoke
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BundledPython = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$VenvPython = Join-Path $Root "venv\Scripts\python.exe"
$Python = if (Test-Path -LiteralPath $BundledPython) { $BundledPython } else { $VenvPython }
if (-not (Test-Path -LiteralPath $Python)) {
    throw "No supported MedAI Python runtime found."
}

$DependencyPaths = @(
    (Join-Path $Root "shared\pydeps"),
    (Join-Path $Root "shared\pydeps_cuda")
) | Where-Object { Test-Path -LiteralPath $_ }
if ($env:PYTHONPATH) { $DependencyPaths += $env:PYTHONPATH }
$env:PYTHONPATH = $DependencyPaths -join ";"

Set-Location -LiteralPath $Root
$Suites = @("shared\tests", "brain\tests", "wrist\tests", "anatomy\tests", "chiron\tests", "dashboard\tests")
$Failures = @()

foreach ($Suite in $Suites) {
    Write-Host "`n[MedAI checks] unittest: $Suite" -ForegroundColor Cyan
    & $Python -m unittest discover -s $Suite -v
    if ($LASTEXITCODE -ne 0) { $Failures += "unittest:$Suite" }
}

if (-not $SkipSmoke) {
    Write-Host "`n[MedAI checks] governed smoke preflight" -ForegroundColor Cyan
    & $Python "smoke_test.py"
    if ($LASTEXITCODE -ne 0) { $Failures += "smoke_test" }
}

Write-Host "`n[MedAI checks] refresh capability audit" -ForegroundColor Cyan
& $Python "tools\audit_medai_capabilities.py"
if ($LASTEXITCODE -ne 0) { $Failures += "capability_audit" }

if ($Failures.Count -gt 0) {
    Write-Host "`nMedAI checks failed: $($Failures -join ', ')" -ForegroundColor Red
    exit 1
}

Write-Host "`nAll MedAI checks passed. This is engineering verification, not clinical validation." -ForegroundColor Green
exit 0
