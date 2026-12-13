$ErrorActionPreference = 'Stop'
$python = 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$script = Join-Path $PSScriptRoot 'scripts\run_brain_validation.py'
& $python $script --device cpu
