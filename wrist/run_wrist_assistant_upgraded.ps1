param(
    [string]$PatientId  = "WRIST-DEMO",
    [string]$Input      = "",
    [string]$Device     = "cpu",
    [float]$Conf        = 0.01,
    [int]$ImgSz         = 640,
    [string]$Model      = "",
    [string]$GroundTruth = ""
)

$ErrorActionPreference = "Stop"

$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot   = Split-Path -Parent $WristRoot
$Python    = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"

if (-not $Input) { $Input = "$WristRoot\inputs\wrist_images" }

Write-Host "=== Wrist Fracture Assistant ===" -ForegroundColor Cyan
Write-Host "Patient : $PatientId"
Write-Host "Input   : $Input"
Write-Host "Device  : $Device"
Write-Host "Conf    : $Conf"
Write-Host "ImgSz   : $ImgSz"
Write-Host ""

$Arguments = @(
  "$WristRoot\scripts\wrist_local_assistant_upgraded.py",
  "--input", $Input,
  "--output", "$WristRoot\outputs\wrist_results_upgraded",
  "--conf", $Conf,
  "--imgsz", $ImgSz,
  "--device", $Device,
  "--patient", $PatientId,
  "--config", "$WristRoot\wrist_local_assistant_config.json"
)
if ($Model) { $Arguments += @("--model", $Model) }
if ($GroundTruth) { $Arguments += @("--ground-truth", $GroundTruth) }

& $Python @Arguments
exit $LASTEXITCODE
