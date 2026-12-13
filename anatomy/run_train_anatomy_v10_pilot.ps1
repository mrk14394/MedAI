param([switch]$Smoke)
$ErrorActionPreference = 'Stop'
$pilotPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$pilotScript = Join-Path $PSScriptRoot 'scripts\train_anatomy_v10_pilot.py'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
$pilotArguments = @('-u', $pilotScript)
if ($Smoke) { $pilotArguments += '--smoke' }
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    & $pilotPython @pilotArguments
    if ($LASTEXITCODE -ne 0) { throw "Anatomy v10 pilot stopped: exit $LASTEXITCODE. Inspect failure.json and stage logs; do not silently retry." }
} finally { Pop-Location }
