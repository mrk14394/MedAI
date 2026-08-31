[CmdletBinding()]
param(
    [switch]$SkipBuildDependencyInstall
)

$ErrorActionPreference = "Stop"
$DashboardDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $DashboardDir
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$RepoPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$Python = if (Test-Path -LiteralPath $BundledPython) {
    $BundledPython
} elseif (Test-Path -LiteralPath $RepoPython) {
    $RepoPython
} else {
    (Get-Command python -ErrorAction Stop).Source
}
$BuildDependencies = Join-Path $DashboardDir ".build_deps"
$WorkPath = Join-Path $DashboardDir ".pyinstaller"
$ReleaseDir = Join-Path $RepoRoot "release"
$Spec = Join-Path $DashboardDir "medai_desktop.spec"
$PreviousPythonPath = $env:PYTHONPATH

try {
    $env:PYTHONPATH = if ($PreviousPythonPath) {
        "$BuildDependencies;$PreviousPythonPath"
    } else {
        $BuildDependencies
    }
    $PyInstallerModule = Join-Path $BuildDependencies "PyInstaller\__init__.py"
    if (-not (Test-Path -LiteralPath $PyInstallerModule)) {
        if ($SkipBuildDependencyInstall) {
            throw "PyInstaller is not installed in dashboard/.build_deps"
        }
        Write-Host "Installing pinned build dependency PyInstaller 6.22.2..." -ForegroundColor Cyan
        & $Python -m pip install --disable-pip-version-check --target $BuildDependencies "PyInstaller==6.22.2"
        if ($LASTEXITCODE -ne 0) { throw "PyInstaller installation failed" }
    }

    New-Item -ItemType Directory -Force -Path $ReleaseDir | Out-Null
    Write-Host "Building MedAI.exe..." -ForegroundColor Cyan
    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        --distpath $ReleaseDir `
        --workpath $WorkPath `
        $Spec
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

    $Executable = Join-Path $ReleaseDir "MedAI.exe"
    if (-not (Test-Path -LiteralPath $Executable)) { throw "Build did not produce $Executable" }
    $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Executable).Hash.ToLowerInvariant()
    "$Hash  MedAI.exe" | Set-Content -LiteralPath (Join-Path $ReleaseDir "MedAI.exe.sha256") -Encoding ascii
    Write-Host "Built: $Executable" -ForegroundColor Green
    Write-Host "SHA-256: $Hash" -ForegroundColor Green
} finally {
    $env:PYTHONPATH = $PreviousPythonPath
}
