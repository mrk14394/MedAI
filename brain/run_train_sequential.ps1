$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent $BrainRoot
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

$env:MEDAI_USE_CUDA_DEPS = "1"
$env:MEDAI_BOOTSTRAPPED = "1"
$env:PYTHONPATH = "$MedAIRoot\shared\pydeps_cuda;$MedAIRoot\shared\pydeps;$MedAIRoot\shared"
$env:YOLO_CONFIG_DIR = "D:\MedAI_Workspace\MedAI"

$LogDir = "$BrainRoot\outputs\training_logs"

Write-Host "[1/2] Starting CLASSIFIER training..."
& $Python "$BrainRoot\scripts\train_brain_classifier.py" `
  --data-root "$MedAIRoot\datasets\brain_mri_classification" `
  --output-dir "$MedAIRoot\shared\runs\classify\brain_resnet18_epic_merged" `
  --epochs 25 `
  --batch-size 32 `
  --image-size 224 `
  --learning-rate 0.0001 `
  --weight-decay 0.0001 `
  --num-workers 2 `
  --val-ratio 0.10 `
  --device cuda `
  --use-pretrained

Write-Host "[2/2] Starting DETECTOR training..."
& $Python "$BrainRoot\scripts\train_brain_detector.py" `
  --data "$MedAIRoot\datasets\brain_detection_yolov11\data.yaml" `
  --model "$MedAIRoot\shared\yolo11n.pt" `
  --epochs 80 `
  --imgsz 640 `
  --batch 16 `
  --workers 0 `
  --device 0 `
  --patience 20 `
  --name "brain_merged_v2" `
  --project "$MedAIRoot\shared\runs\detect"

Write-Host "All training complete."
