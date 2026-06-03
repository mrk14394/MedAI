# Quick Start Commands

## List available baseline targets
```powershell
cd C:\Users\USER\Desktop\MedAI+CHIRON\MedAI
.\run_quick_start_baseline.ps1 -List
```

## Check brain baseline before training
```powershell
cd C:\Users\USER\Desktop\MedAI+CHIRON\MedAI
.\run_quick_start_baseline.ps1 -Target brain -DryRun
```

## Train brain baseline
```powershell
cd C:\Users\USER\Desktop\MedAI+CHIRON\MedAI
.\run_quick_start_baseline.ps1 -Target brain
```

## Train wrist baseline
```powershell
cd C:\Users\USER\Desktop\MedAI+CHIRON\MedAI
.\run_quick_start_baseline.ps1 -Target wrist
```

## Train medical5 only as a reference check
```powershell
cd C:\Users\USER\Desktop\MedAI+CHIRON\MedAI
.\run_quick_start_baseline.ps1 -Target medical5 -DryRun
```
