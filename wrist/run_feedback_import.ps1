param(
    [Parameter(Mandatory=$true)][string]$InputCsv,
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script = Join-Path $WristRoot "scripts\import_wrist_expert_feedback.py"
$Arguments = @($Script, "--review-csv", $InputCsv)
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
