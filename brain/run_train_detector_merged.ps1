$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $BrainRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script = Join-Path $BrainRoot "scripts\train_brain_detector.py"

$env:MEDAI_USE_CUDA_DEPS = "1"
$env:MEDAI_BOOTSTRAPPED = "1"
$env:PYTHONPATH = "$MedAIRoot\shared\pydeps_cuda;$MedAIRoot\shared\pydeps;$MedAIRoot\shared"
$env:YOLO_CONFIG_DIR = "D:\MedAI_Workspace\MedAI"

& $Python $Script `
  --data "$MedAIRoot\datasets\brain_detection_yolov11\data.yaml" `
  --model "$MedAIRoot\shared\yolo11n.pt" `
  --epochs 80 `
  --imgsz 640 `
  --batch 16 `
  --workers 2 `
  --device 0 `
  --patience 20 `
  --name "brain_merged_v2" `
  --project "$MedAIRoot\shared\runs\detect"
