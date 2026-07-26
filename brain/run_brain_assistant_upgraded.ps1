$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $BrainRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"

& $Python "$BrainRoot\scripts\brain_local_assistant_upgraded.py" `
  --input "$BrainRoot\inputs\brain_images" `
  --output "$BrainRoot\outputs\brain_results_upgraded" `
  --conf 0.10 `
  --device cpu
