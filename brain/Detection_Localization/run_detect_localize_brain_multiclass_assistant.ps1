$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$configPath = Join-Path $scriptDir "brain_multiclass_local_assistant_config.json"
$assistantPath = Join-Path $scriptDir "scripts\brain_multiclass_local_assistant.py"

if (-not (Test-Path $python)) {
    Write-Host "Bundled Python not found: $python" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $configPath)) {
    Write-Host "Config not found: $configPath" -ForegroundColor Red
    exit 1
}

$config = Get-Content $configPath -Raw | ConvertFrom-Json
$mode = "pt"
if ($config.model_selector -and $config.model_selector.mode) {
    $mode = [string]$config.model_selector.mode
}

if ($config.performance -and $config.performance.prefer_onnx -and $mode -eq "pt") {
    if ($config.model_selector.onnx_int8_path -and (Test-Path $config.model_selector.onnx_int8_path)) {
        $mode = "onnx_int8"
    }
    elseif ($config.model_selector.onnx_path -and (Test-Path $config.model_selector.onnx_path)) {
        $mode = "onnx"
    }
}

$modelPath = $null
switch ($mode.ToLower()) {
    "onnx" { $modelPath = $config.model_selector.onnx_path }
    "onnx_int8" { $modelPath = $config.model_selector.onnx_int8_path }
    default { $modelPath = $config.model_selector.pt_path }
}

if (-not $modelPath -or -not (Test-Path $modelPath)) {
    Write-Host "Requested model missing for mode '$mode'. Falling back to PT." -ForegroundColor Yellow
    $mode = "pt"
    $modelPath = $config.model_selector.pt_path
}

if (-not (Test-Path $modelPath)) {
    Write-Host "No usable model file found. Checked: $modelPath" -ForegroundColor Red
    exit 1
}

Write-Host "Running Brain multiclass assistant" -ForegroundColor Cyan
Write-Host "Mode: $mode" -ForegroundColor Cyan
Write-Host "Model: $modelPath" -ForegroundColor Cyan

& $python $assistantPath --config $configPath
