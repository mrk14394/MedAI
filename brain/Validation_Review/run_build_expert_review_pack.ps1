$ErrorActionPreference = 'Stop'
$python = 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$script = Join-Path $PSScriptRoot 'scripts\build_expert_review_pack.py'
& $python $script
