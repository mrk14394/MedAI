$ErrorActionPreference = 'Stop'
$python = 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$script = Join-Path $PSScriptRoot 'scripts\brain_classifier_local.py'
$config = Join-Path $PSScriptRoot 'brain_classifier_config.json'
& $python $script --config $config --device cpu
