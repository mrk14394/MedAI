param(
    [string]$DataRoot = "D:\MedAI+CHIRON\MedAI\datasets\brain_classifier_library_merged",
    [string]$OutputDir = "D:\MedAI+CHIRON\MedAI\shared\runs\classify\brain_resnet18_classifier_library_merged",
    [int]$Epochs = 12,
    [int]$BatchSize = 16,
    [int]$ImageSize = 224,
    [string]$Device = "cpu",
    [switch]$UsePretrained
)

$python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$script = "D:\MedAI+CHIRON\MedAI\brain\Classification\train_brain_classifier_model.py"

$command = "& `"$python`" `"$script`" --data-root `"$DataRoot`" --output-dir `"$OutputDir`" --epochs $Epochs --batch-size $BatchSize --image-size $ImageSize --device $Device"
if ($UsePretrained) { $command += " --use-pretrained" }

Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $command) -WorkingDirectory "D:\MedAI+CHIRON\MedAI\brain\Classification"
