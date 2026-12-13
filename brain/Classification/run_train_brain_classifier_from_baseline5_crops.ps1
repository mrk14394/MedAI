param(
    [string]$DataRoot = "D:\MedAI+CHIRON\MedAI\datasets\brain_classifier_from_baseline5_crops",
    [string]$OutputDir = "D:\MedAI+CHIRON\MedAI\shared\runs\classify\brain_resnet18_classifier_from_baseline5_crops",
    [int]$Epochs = 10,
    [int]$BatchSize = 8,
    [int]$ImageSize = 224,
    [string]$Device = "cpu"
)

$python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$script = "D:\MedAI+CHIRON\MedAI\brain\Classification\train_brain_classifier_model.py"
& $python $script --data-root $DataRoot --output-dir $OutputDir --epochs $Epochs --batch-size $BatchSize --image-size $ImageSize --device $Device
