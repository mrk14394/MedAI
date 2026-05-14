$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "Bundled Python not found: $python" -ForegroundColor Red
    exit 1
}

& $python (Join-Path $scriptDir "scripts\brain_medical5_local_assistant.py")

