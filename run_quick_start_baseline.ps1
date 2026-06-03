param(
    [ValidateSet("brain", "wrist", "medical5")]
    [string]$Target,
    [switch]$List,
    [switch]$DryRun,
    [int]$Epochs = 0,
    [int]$Batch = 0,
    [int]$ImgSz = 0,
    [string]$Device = 'cpu',
    [int]$Workers = 0,
    [switch]$Amp
)

$python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (!(Test-Path $python)) {
    $python = 'python'
}

$scriptPath = Join-Path $PSScriptRoot 'train_quick_start_baseline.py'
$argsList = @($scriptPath)
if ($List) {
    $argsList += '--list'
} else {
    if ($Target) { $argsList += @('--target', $Target) }
    if ($DryRun) { $argsList += '--dry-run' }
    if ($Epochs -gt 0) { $argsList += @('--epochs', $Epochs) }
    if ($Batch -gt 0) { $argsList += @('--batch', $Batch) }
    if ($ImgSz -gt 0) { $argsList += @('--imgsz', $ImgSz) }
    if ($Device) { $argsList += @('--device', $Device) }
    if ($Workers -ge 0) { $argsList += @('--workers', $Workers) }
    if ($Amp) { $argsList += '--amp' }
}

& $python @argsList
