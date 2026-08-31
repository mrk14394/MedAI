$ErrorActionPreference = "Stop"

$DashboardDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $DashboardDir
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$RepoPython = Join-Path $RepoRoot "venv\Scripts\python.exe"
$Python = if (Test-Path -LiteralPath $BundledPython) {
    $BundledPython
} elseif (Test-Path -LiteralPath $RepoPython) {
    $RepoPython
} else {
    (Get-Command python -ErrorAction Stop).Source
}
$Server = Join-Path $DashboardDir "app_server.py"
$LogDir = Join-Path $DashboardDir "runtime"
$StatusLog = Join-Path $LogDir "startup.status.log"
$OutLog = Join-Path $LogDir "server.stdout.log"
$ErrorLog = Join-Path $LogDir "server.stderr.log"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$Listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
if ($Listener) {
    "MedAI dashboard already listening on http://127.0.0.1:8765" |
        Out-File -FilePath $StatusLog -Encoding utf8
    exit 0
}
if (-not (Test-Path -LiteralPath $Server)) {
    throw "Dashboard server not found: $Server"
}

$Process = Start-Process -FilePath $Python `
    -ArgumentList "`"$Server`" --no-browser" `
    -WorkingDirectory $RepoRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $OutLog `
    -RedirectStandardError $ErrorLog `
    -PassThru

for ($Attempt = 0; $Attempt -lt 20; $Attempt++) {
    Start-Sleep -Milliseconds 250
    if ($Process.HasExited) {
        throw "MedAI dashboard exited during startup. Check $ErrorLog"
    }
    $Listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue
    if ($Listener) {
        "Started MedAI dashboard at http://127.0.0.1:8765 (PID $($Process.Id))" |
            Out-File -FilePath $StatusLog -Encoding utf8
        exit 0
    }
}

throw "MedAI dashboard did not listen on port 8765 within five seconds. Check $ErrorLog"
