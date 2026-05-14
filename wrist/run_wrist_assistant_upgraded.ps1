$ErrorActionPreference = "Stop"

$WristRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $WristRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"

& $Python "$WristRoot\scripts\wrist_local_assistant_upgraded.py" `
  --input "$WristRoot\inputs\wrist_images" `
  --output "$WristRoot\outputs\wrist_results_upgraded" `
  --conf 0.01 `
  --device cpu

