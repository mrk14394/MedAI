param(
    [string]$Session = "",
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ScriptPath = Join-Path $BrainRoot "scripts\run_engineering_qa.py"

$ArgsList = @($ScriptPath)
if ($Session -ne "") {
    $ArgsList += @("--session", $Session)
}
if ($Output -ne "") {
    $ArgsList += @("--output", $Output)
}

python @ArgsList
