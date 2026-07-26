param(
    [string]$RunDirectory = "shared\runs\detect\wrist_v6_group_clean_yolo11s",
    [int]$TotalEpochs = 100,
    [int]$RefreshSeconds = 5
)

$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "Wrist v6 Training - Detailed Live Monitor"
$runPath = (Resolve-Path $RunDirectory).Path
$resultsPath = Join-Path $runPath "results.csv"
$lastWeights = Join-Path $runPath "weights\last.pt"
$bestWeights = Join-Path $runPath "weights\best.pt"

function Format-Metric([object]$Value, [int]$Digits = 5) {
    if ($null -eq $Value -or "$Value" -eq "") { return "-" }
    return ([double]$Value).ToString("F$Digits")
}

while ($true) {
    $rows = @(Import-Csv -LiteralPath $resultsPath)
    $latest = if ($rows.Count) { $rows[-1] } else { $null }
    $trainingProcesses = @(Get-CimInstance Win32_Process | Where-Object {
        $_.Name -match '^python' -and $_.CommandLine -match 'train_wrist_v6_group_clean.py'
    })

    Clear-Host
    Write-Host "WRIST v6 GROUP-CLEAN TRAINING" -ForegroundColor Cyan
    Write-Host ("=" * 78) -ForegroundColor DarkGray
    Write-Host "Run:        $runPath"
    Write-Host "Updated:    $((Get-Item -LiteralPath $resultsPath).LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'))"
    Write-Host "Process:    $(if ($trainingProcesses.Count) { 'RUNNING' } else { 'STOPPED' })" -ForegroundColor $(if ($trainingProcesses.Count) { 'Green' } else { 'Red' })
    Write-Host "PID(s):     $($trainingProcesses.ProcessId -join ', ')"

    if ($null -ne $latest) {
        $completed = [int]$latest.epoch
        $progress = 100.0 * $completed / [math]::Max($TotalEpochs, 1)
        $elapsed = [TimeSpan]::FromSeconds([double]$latest.time)
        $best = $rows | Sort-Object { [double]$_.'metrics/mAP50-95(B)' } -Descending | Select-Object -First 1

        Write-Host "Epoch:      $completed / $TotalEpochs  ($($progress.ToString('F1'))%)" -ForegroundColor Yellow
        Write-Host "Train time: $($elapsed.ToString('dd\.hh\:mm\:ss'))"
        Write-Host "Best epoch: $($best.epoch)  | best mAP50-95: $(Format-Metric $best.'metrics/mAP50-95(B)')"
        Write-Host ""
        Write-Host "LATEST LOSSES" -ForegroundColor Cyan
        Write-Host "  Train  box=$(Format-Metric $latest.'train/box_loss')  cls=$(Format-Metric $latest.'train/cls_loss')  dfl=$(Format-Metric $latest.'train/dfl_loss')"
        Write-Host "  Valid  box=$(Format-Metric $latest.'val/box_loss')  cls=$(Format-Metric $latest.'val/cls_loss')  dfl=$(Format-Metric $latest.'val/dfl_loss')"
        Write-Host ""
        Write-Host "LATEST VALIDATION METRICS" -ForegroundColor Cyan
        Write-Host "  Precision : $(Format-Metric $latest.'metrics/precision(B)')"
        Write-Host "  Recall    : $(Format-Metric $latest.'metrics/recall(B)')"
        Write-Host "  mAP50     : $(Format-Metric $latest.'metrics/mAP50(B)')"
        Write-Host "  mAP50-95  : $(Format-Metric $latest.'metrics/mAP50-95(B)')"
        Write-Host "  LR pg0/1/2: $(Format-Metric $latest.'lr/pg0' 7) / $(Format-Metric $latest.'lr/pg1' 7) / $(Format-Metric $latest.'lr/pg2' 7)"
        Write-Host ""
        Write-Host "RECENT EPOCHS" -ForegroundColor Cyan
        $rows | Select-Object -Last 10 | ForEach-Object {
            [pscustomobject]@{
                Epoch = $_.epoch
                BoxLoss = Format-Metric $_.'train/box_loss' 4
                ClsLoss = Format-Metric $_.'train/cls_loss' 4
                Precision = Format-Metric $_.'metrics/precision(B)' 4
                Recall = Format-Metric $_.'metrics/recall(B)' 4
                mAP50 = Format-Metric $_.'metrics/mAP50(B)' 4
                'mAP50-95' = Format-Metric $_.'metrics/mAP50-95(B)' 4
            }
        } | Format-Table -AutoSize
    } else {
        Write-Host "Waiting for the first completed epoch..." -ForegroundColor Yellow
    }

    Write-Host "Weights:" -ForegroundColor Cyan
    foreach ($weight in @($bestWeights, $lastWeights)) {
        if (Test-Path -LiteralPath $weight) {
            $item = Get-Item -LiteralPath $weight
            Write-Host "  $($item.Name): $([math]::Round($item.Length / 1MB, 1)) MB | $($item.LastWriteTime.ToString('HH:mm:ss'))"
        }
    }
    Write-Host ""
    Write-Host "Refresh every $RefreshSeconds seconds. Ctrl+C closes monitor only; training continues." -ForegroundColor DarkGray
    Start-Sleep -Seconds ([math]::Max($RefreshSeconds, 2))
}
