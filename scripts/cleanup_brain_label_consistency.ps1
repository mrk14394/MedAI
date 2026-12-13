param(
    [string]$DatasetRoot = 'D:\MedAI_Datasets\prepared\brain_bbox_negative_converted_20260605_155545'
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $DatasetRoot)) {
    throw "Dataset root not found: $DatasetRoot"
}

$labelFiles = Get-ChildItem -LiteralPath $DatasetRoot -Recurse -File -Filter *.txt | Where-Object { $_.FullName -like '*\labels\*' }
$updated = 0
$emptiedNoTumor = 0
$checked = 0

foreach ($file in $labelFiles) {
    $checked++
    $rel = $file.FullName.Substring($DatasetRoot.Length + 1)
    $parts = $rel -split '\\'
    if ($parts.Length -lt 4) { continue }
    $folderClass = $parts[1]
    $raw = Get-Content -LiteralPath $file.FullName -Raw
    if ($null -eq $raw) { $raw = '' }

    switch ($folderClass) {
        'No Tumor' {
            if ($raw -ne '') {
                Set-Content -LiteralPath $file.FullName -Value '' -Encoding ascii
                $emptiedNoTumor++
                $updated++
            }
            continue
        }
        'Glioma' { $expected = '0' }
        'Meningioma' { $expected = '1' }
        'Pituitary' { $expected = '2' }
        default { continue }
    }

    $text = $raw.Trim()
    if ($text -eq '') { continue }
    $lines = $text -split "`r?`n"
    $changed = $false
    $fixedLines = foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if ($trimmed -eq '') { continue }
        $tokens = $trimmed -split '\s+'
        if ($tokens.Count -gt 0 -and $tokens[0] -ne $expected) {
            $tokens[0] = $expected
            $changed = $true
        }
        ($tokens -join ' ')
    }
    if ($changed) {
        Set-Content -LiteralPath $file.FullName -Value ($fixedLines -join "`n") -Encoding ascii
        $updated++
    }
}

$summary = [PSCustomObject]@{
    DatasetRoot = $DatasetRoot
    CheckedLabelFiles = $checked
    UpdatedFiles = $updated
    EmptiedNoTumorFiles = $emptiedNoTumor
}
$summary | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $DatasetRoot 'label_cleanup_summary.json') -Encoding UTF8

Write-Output "Dataset root: $DatasetRoot"
Write-Output "Checked label files: $checked"
Write-Output "Updated files: $updated"
Write-Output "Emptied No Tumor files: $emptiedNoTumor"
