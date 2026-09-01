param([Parameter(Mandatory=$true)][string]$Session)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $AnatomyRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = @((Join-Path $MedAIRoot "shared\pydeps"), (Join-Path $MedAIRoot "shared\pydeps_cuda")) -join ";"
& $Python (Join-Path $AnatomyRoot "scripts\run_anatomy_qa.py") --session $Session
exit $LASTEXITCODE
