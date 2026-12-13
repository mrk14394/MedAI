param(
    [string]$Config = "D:\MedAI+CHIRON\MedAI\brain\brain_baseline5_combined_assistant_config.json",
    [string]$OutputRoot = "D:\MedAI+CHIRON\MedAI\brain\outputs\classifier_crop_dataset_baseline5",
    [int]$Limit = 0
)

$python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$script = "D:\MedAI+CHIRON\MedAI\brain\Dataset_Preparation\build_brain_classifier_crop_dataset_from_baseline5.py"
& $python $script --config $Config --output-root $OutputRoot --limit $Limit
