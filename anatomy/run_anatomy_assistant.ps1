param(
    [string]$CaseRef = "ANATOMY-DEMO",
    [string]$Input = "",
    [string]$Output = "",
    [string]$Device = "cpu",
    [Nullable[double]]$Conf = $null,
    [Nullable[int]]$ImgSz = $null,
    [string]$Model = ""
)

$ErrorActionPreference = "Stop"
$AnatomyRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $AnatomyRoot
$BundledPython = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$VenvPython = Join-Path $MedAIRoot "venv\Scripts\python.exe"
$Python = if (Test-Path -LiteralPath $BundledPython) { $BundledPython } else { $VenvPython }
if (-not (Test-Path -LiteralPath $Python)) { throw "No supported MedAI Python runtime found." }
$env:PYTHONPATH = @(
    (Join-Path $MedAIRoot "shared\pydeps"),
    (Join-Path $MedAIRoot "shared\pydeps_cuda")
) -join ";"
if (-not $Input) { $Input = Join-Path $AnatomyRoot "inputs\anatomy_images" }
if (-not $Output) { $Output = Join-Path $AnatomyRoot "outputs\anatomy_results_experimental" }
$Arguments = @(
    (Join-Path $AnatomyRoot "scripts\anatomy_local_assistant.py"),
    "--input", $Input,
    "--output", $Output,
    "--patient", $CaseRef,
    "--device", $Device,
    "--config", (Join-Path $AnatomyRoot "anatomy_local_assistant_config.json")
)
if ($PSBoundParameters.ContainsKey('Conf')) { $Arguments += @("--conf", $Conf) }
if ($PSBoundParameters.ContainsKey('ImgSz')) { $Arguments += @("--imgsz", $ImgSz) }
if ($Model) { $Arguments += @("--model", $Model) }
Write-Host "Anatomy candidate inference — EXPERIMENTAL / HUMAN REVIEW REQUIRED" -ForegroundColor Yellow
& $Python @Arguments
exit $LASTEXITCODE
