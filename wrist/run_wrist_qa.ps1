param(
    [string]$Session = "",
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"
$Arguments = @("$WristRoot\scripts\run_wrist_qa.py")
if ($Session) { $Arguments += @("--session", $Session) }
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
