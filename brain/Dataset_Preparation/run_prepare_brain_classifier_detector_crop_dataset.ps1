param(
    [string]$Manifest = "D:\MedAI+CHIRON\MedAI\brain\outputs\classifier_crop_dataset_baseline5\crop_manifest.csv",
    [string]$Target = "D:\MedAI+CHIRON\MedAI\datasets\brain_classifier_from_baseline5_crops",
    [int]$Seed = 42,
    [double]$TestRatio = 0.2
)

$python = "C:\Users\USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$script = "D:\MedAI+CHIRON\MedAI\brain\Dataset_Preparation\prepare_brain_classifier_detector_crop_dataset.py"
& $python $script --manifest $Manifest --target $Target --seed $Seed --test-ratio $TestRatio
