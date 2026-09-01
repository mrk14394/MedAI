param(
    [Parameter(Mandatory=$true)][string]$InputCsv,
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $AnatomyRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Tool = Join-Path $MedAIRoot "tools\build_clinical_metrics_report.py"
$Arguments = @($Tool, "--modality", "anatomy", "--input", $InputCsv)
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
