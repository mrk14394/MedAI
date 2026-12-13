param(
    [string]$Target = "D:\MedAI+CHIRON\MedAI\datasets\brain_classifier_library_merged",
    [int]$Seed = 42,
    [int]$FourClassLimitPerClass = 500
)

$python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$script = "D:\MedAI+CHIRON\MedAI\brain\Dataset_Preparation\prepare_brain_classifier_library_merged_dataset.py"
& $python $script --target $Target --seed $Seed --fourclass-limit-per-class $FourClassLimitPerClass
