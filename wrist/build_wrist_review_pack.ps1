param(
    [Parameter(Mandatory=$true)][string]$Session,
    [int]$MaxCases = 200,
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"
$Arguments = @("$WristRoot\scripts\build_wrist_review_pack.py", "--session", $Session, "--max-cases", $MaxCases)
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
