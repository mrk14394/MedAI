# MedAI Local Review 1.1.0

`MedAI.exe` is the Windows desktop launcher for the same local web application
served by `dashboard/app_server.py`. It bundles the UI and local HTTP server,
but intentionally does not duplicate large model weights or the ML Python
runtime. Keep `release/MedAI.exe` inside the MedAI checkout, or set:

```powershell
$env:MEDAI_HOME = "D:\path\to\MedAI"
$env:MEDAI_PYTHON = "D:\path\to\python.exe"
```

Then double-click `MedAI.exe`. The application binds only to
`127.0.0.1`, opens the browser, and can be stopped with **ปิดแอป** in the UI.
Desktop runtime data is stored under `%LOCALAPPDATA%\MedAI\runtime`.

Supported input: DICOM (`.dcm`, `.dicom`), TIFF (including multi-page and
16-bit), JPG, PNG, BMP, and WebP. Inputs are normalized to metadata-free 8-bit
PNG frames before inference. Raw staging files are deleted immediately after
normalization; the manifest retains only non-identifying technical metadata
and SHA-256 hashes. Compressed DICOM transfer syntaxes require the pixel-data
plugins installed by `pydicom[pixeldata]`.

This is a research application, not a diagnostic medical device. All outputs
require qualified clinical review.
