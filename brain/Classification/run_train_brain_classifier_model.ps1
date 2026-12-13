$ErrorActionPreference = 'Stop'
$python = 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$script = Join-Path $PSScriptRoot 'scripts\train_brain_classifier.py'
& $python $script --device cpu
