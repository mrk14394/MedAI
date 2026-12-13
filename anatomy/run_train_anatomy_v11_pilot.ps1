param([switch]$Smoke)
$ErrorActionPreference = 'Stop'
$pilotPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$pilotScript = Join-Path $PSScriptRoot 'scripts\train_anatomy_v11_pilot.py'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    # A default launch is the bounded smoke -> full pilot workflow, never an
    # unverified full GPU run. -Smoke performs only the engineering smoke.
    & $pilotPython -u $pilotScript --smoke
    if ($LASTEXITCODE -ne 0) { throw "Anatomy v11 smoke stopped: exit $LASTEXITCODE. Full training was not started." }
    if (-not $Smoke) {
        & $pilotPython -u $pilotScript
        if ($LASTEXITCODE -ne 0) { throw "Anatomy v11 pilot stopped: exit $LASTEXITCODE. Inspect logs; no automatic retries." }
    }
} finally { Pop-Location }
