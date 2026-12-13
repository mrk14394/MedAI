param(
    [int]$Epochs = 5,
    [int]$Batch = 4,
    [string]$Device = 'cpu',
    [int]$Workers = 0
)

Set-Location 'D:\MedAI+CHIRON\MedAI'
Write-Host 'Starting MedAI brain multi-epoch run on cleaned negative-converted dataset...' -ForegroundColor Cyan
Write-Host "Epochs: $Epochs | Batch: $Batch | Device: $Device | Workers: $Workers" -ForegroundColor Yellow
Write-Host 'Dataset: D:\MedAI_Datasets\prepared\brain_bbox_negative_converted_20260605_155545' -ForegroundColor Yellow
Write-Host ''

powershell -NoProfile -ExecutionPolicy Bypass -File '.\run_quick_start_baseline.ps1' -Target brain -Epochs $Epochs -Batch $Batch -Device $Device -Workers $Workers

Write-Host ''
Write-Host 'Run finished. You can inspect the newest run under runs\detect.' -ForegroundColor Green
Write-Host 'Press Enter to close this window.' -ForegroundColor DarkGray
[void][System.Console]::ReadLine()
