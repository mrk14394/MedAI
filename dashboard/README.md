# MedAI local web + Windows app

Run the web application from PowerShell:

```powershell
Set-Location 'D:\MedAI+CHIRON\MedAI'
.\dashboard\run_dashboard.ps1
```

The launcher opens `http://127.0.0.1:8765`. Keep its terminal open and press
Ctrl+C to stop, or use **ปิดแอป** in the page. The server binds only to
localhost. Web runtime data is stored in `dashboard/runtime/`, which is
ignored by Git.

Build the Windows launcher:

```powershell
.\dashboard\build_app.ps1
```

This produces `release/MedAI.exe` and its SHA-256 checksum. The executable
bundles the UI/server, while model weights and the ML Python runtime remain in
the local MedAI checkout to avoid duplicating multi-gigabyte research assets.
Use `MEDAI_HOME` and `MEDAI_PYTHON` if the executable is moved elsewhere.

The upload adapter accepts DICOM, multi-page/16-bit TIFF, JPG, PNG, BMP, and
WebP. It converts every input frame to metadata-free 8-bit PNG before model
inference and deletes the raw staging copy after normalization. The audit
manifest contains only technical rendering fields and SHA-256 hashes; use
pseudonymous case references only.

The UI calls only the active governed Brain and Wrist assistants and displays
their generated visual panels, heatmaps, reports, and logs. Anatomy remains
visible but disabled until a candidate passes promotion gates; legacy
Tumor/Medical5 is not runnable. The app does not alter model thresholds or the
active model registry.
