# MedAI local dashboard

From PowerShell:

```powershell
Set-Location 'D:\MedAI+CHIRON\MedAI'
.\dashboard\run_dashboard.ps1
```

The launcher opens `http://127.0.0.1:8765`. Keep its terminal open and press
Ctrl+C to stop. The server does not listen on the LAN. Uploaded images, logs,
and generated results are stored in `dashboard/runtime/`, which is ignored by
Git. Use pseudonymous case references only.

This UI calls the existing Brain and Wrist upgraded assistants and displays
their generated visual panels, heatmaps, reports, and logs. It does not alter
model thresholds or the active model registry.
