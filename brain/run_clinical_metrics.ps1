param(
    [string]$InputCsv = "",
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $BrainRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Tool = Join-Path $MedAIRoot "tools\build_clinical_metrics_report.py"
if (-not $InputCsv) {
    $InputCsv = Join-Path $BrainRoot "validation\clinical_review_pack\clinical_review_template.csv"
}
$Arguments = @($Tool, "--modality", "brain", "--input", $InputCsv)
if ($Output) { $Arguments += @("--output", $Output) }
& $Python @Arguments
exit $LASTEXITCODE
