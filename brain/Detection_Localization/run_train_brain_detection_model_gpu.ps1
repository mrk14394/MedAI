$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script = Join-Path $BrainRoot "scripts\train_brain_detector.py"
$env:MEDAI_USE_CUDA_DEPS = "1"

& $Python $Script `
  --data "D:\MedAI_Workspace\MedAI\datasets\brain_detection_yolov11\data.yaml" `
  --model "D:\MedAI_Workspace\MedAI\shared\yolo11n.pt" `
  --epochs 80 `
  --imgsz 640 `
  --batch 8 `
  --device 0 `
  --name "brain_yolo11n_localization"
