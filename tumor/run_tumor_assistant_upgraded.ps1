$ErrorActionPreference = "Stop"

$TumorRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedRoot = Split-Path -Parent $TumorRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"

& $Python "$TumorRoot\scripts\tumor_local_assistant_upgraded.py" `
  --input "$TumorRoot\inputs\brain_images" `
  --output "$TumorRoot\outputs\tumor_results_upgraded" `
  --conf 0.10 `
  --device cpu

