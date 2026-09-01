param(
    [Parameter(Mandatory=$true)][string]$InputCsv,
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $AnatomyRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = @((Join-Path $MedAIRoot "shared\pydeps"), (Join-Path $MedAIRoot "shared\pydeps_cuda")) -join ";"
$Arguments = @((Join-Path $AnatomyRoot "scripts\import_anatomy_expert_feedback.py"), "--review-csv", $InputCsv)
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
