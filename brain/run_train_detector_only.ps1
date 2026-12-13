$ErrorActionPreference = "Stop"

$MedAIRoot = "D:\MedAi+Chiron\MedAI"
$Python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

$env:MEDAI_USE_CUDA_DEPS = "1"
$env:MEDAI_BOOTSTRAPPED = "1"
$env:PYTHONPATH = "$MedAIRoot\shared\pydeps_cuda;$MedAIRoot\shared\pydeps;$MedAIRoot\shared"
$env:YOLO_CONFIG_DIR = "D:\MedAI_Workspace\MedAI"

& $Python "$MedAIRoot\brain\scripts\train_detector_cuda_launcher.py" `
  --data "$MedAIRoot\datasets\brain_detection_yolov11\data.yaml" `
  --model "$MedAIRoot\shared\yolo11s.pt" `
  --epochs 80 `
  --imgsz 512 `
  --batch 8 `
  --workers 2 `
  --device 0 `
  --patience 20 `
  --name "brain_merged_v3s" `
  --project "$MedAIRoot\shared\runs\detect"
