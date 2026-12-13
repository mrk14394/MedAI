$ErrorActionPreference = "Stop"

$BrainRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$MedAIRoot = Split-Path -Parent (Split-Path -Parent $BrainRoot)
$Python    = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Script    = Join-Path $BrainRoot "train_brain_detection_model.py"
$env:MEDAI_USE_CUDA_DEPS = "1"

& $Python $Script `
  --data    "$MedAIRoot\datasets\brain_detection_yolov11\data.yaml" `
  --model   "$MedAIRoot\shared\yolo11s.pt" `
  --epochs  80 `
  --imgsz   512 `
  --batch   8 `
  --workers 2 `
  --device  0 `
  --patience 20 `
  --project "$MedAIRoot\shared\runs\detect" `
  --name    "brain_merged_v4s"
