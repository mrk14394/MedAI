$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Python = if (Test-Path -LiteralPath $BundledPython) { $BundledPython } else { "python" }
Set-Location -LiteralPath $RepoRoot
Write-Host "Opening MedAI dashboard at http://127.0.0.1:8765" -ForegroundColor Cyan
Start-Process "http://127.0.0.1:8765"
& $Python "dashboard\server.py"
