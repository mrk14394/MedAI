$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $BrainRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script = Join-Path $BrainRoot "scripts\train_brain_classifier.py"

$env:MEDAI_USE_CUDA_DEPS = "1"
$env:MEDAI_BOOTSTRAPPED = "1"
$env:PYTHONPATH = "$MedAIRoot\shared\pydeps_cuda;$MedAIRoot\shared\pydeps;$MedAIRoot\shared"
$env:YOLO_CONFIG_DIR = "D:\MedAI_Workspace\MedAI"

& $Python $Script `
  --data-root "$MedAIRoot\datasets\brain_mri_classification" `
  --output-dir "$MedAIRoot\shared\runs\classify\brain_resnet18_epic_merged_v2" `
  --epochs 25 `
  --batch-size 32 `
  --image-size 224 `
  --learning-rate 0.0001 `
  --weight-decay 0.0001 `
  --num-workers 2 `
  --val-ratio 0.10 `
  --device cuda `
  --use-pretrained
