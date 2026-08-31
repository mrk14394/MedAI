param(
    [string]$InputCsv = "",
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script = Join-Path $BrainRoot "scripts\feedback_import.py"

# Optional: override the input CSV path.
# Usage:  .\run_feedback_import.ps1
# Usage:  .\run_feedback_import.ps1 -InputCsv "path\to\filled_template.csv"
$ArgumentList = @()
if ($InputCsv) { $ArgumentList += @("--input", $InputCsv) }
if ($Output) { $ArgumentList += @("--output", $Output) }

& $Python $Script @ArgumentList
exit $LASTEXITCODE
