$ErrorActionPreference = 'Stop'
$BrainRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$MedRoot = Split-Path -Parent $BrainRoot
$Python = 'C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH = "$MedRoot\shared\pydeps;$MedRoot\shared\pydeps_cuda"
& $Python "$BrainRoot\Detection_Localization\detect_localize_classify_brain_assistant_baseline5.py" --config "$BrainRoot\brain_baseline5_combined_assistant_config.json" --input "$BrainRoot\inputs\brain_images" --output "$BrainRoot\outputs\brain_baseline5_combined_demo" --device cpu
