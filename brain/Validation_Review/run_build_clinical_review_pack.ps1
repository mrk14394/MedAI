param(
    [string]$Session = "",
    [string]$Output = "",
    [int]$MaxPerGroup = 0
)

$ErrorActionPreference = "Stop"
$ScriptPath = Join-Path $PSScriptRoot "scripts\build_clinical_review_pack.py"

$ArgsList = @($ScriptPath)
if ($Session -ne "") {
    $ArgsList += @("--session", $Session)
}
if ($Output -ne "") {
    $ArgsList += @("--output", $Output)
}
if ($MaxPerGroup -gt 0) {
    $ArgsList += @("--max-per-group", $MaxPerGroup)
}

python @ArgsList
