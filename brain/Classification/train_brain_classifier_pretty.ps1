param(
    [string]$Python,
    [string]$Script,
    [string]$DataRoot,
    [string]$OutputDir,
    [int]$Epochs = 12,
    [int]$BatchSize = 16,
    [int]$ImageSize = 224,
    [string]$Device = 'cpu',
    [switch]$UsePretrained
)

$host.UI.RawUI.BufferSize = New-Object System.Management.Automation.Host.Size(260,5000)
$host.UI.RawUI.WindowSize = New-Object System.Management.Automation.Host.Size(220,40)

$args = @(
    $Script,
    '--data-root', $DataRoot,
    '--output-dir', $OutputDir,
    '--epochs', $Epochs,
    '--batch-size', $BatchSize,
    '--image-size', $ImageSize,
    '--device', $Device
)
if ($UsePretrained) { $args += '--use-pretrained' }

& $Python @args | ForEach-Object {
    if ($_ -match '^\{') {
        try {
            $j = $_ | ConvertFrom-Json
            Write-Host ("Epoch {0} | train_loss={1} | val_loss={2} | val_acc={3}% | val_f1={4}" -f $j.epoch, ([math]::Round($j.train_loss,4)), ([math]::Round($j.val_loss,4)), ([math]::Round($j.val_accuracy*100,2)), ([math]::Round($j.val_f1_weighted,4)))
        } catch {
            Write-Host $_
        }
    } else {
        Write-Host $_
    }
}
