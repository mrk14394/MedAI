# MedAI Local Review 1.0.0 release report

**Date:** 2026-09-01 (Asia/Bangkok)
**Targets:** local web application and Windows x64 executable
**Safety classification:** research-only AI-assisted review; not a diagnostic medical device

## Release artifacts

| Artifact | Value |
|---|---|
| Windows launcher | `release/MedAI.exe` |
| File version | 1.0.0 |
| Size | 9,405,299 bytes |
| SHA-256 | `be2e8f2973b53cfdfd639a2d96598584814d24de48cf0aa5ef8ba59380bfa05f` |
| Checksum file | `release/MedAI.exe.sha256` |
| Web entry point | `dashboard/app_server.py` |
| Build tool | PyInstaller 6.22.2, Python 3.12.13, Windows x64 |

The executable contains the UI and local HTTP server. It deliberately uses
the governed model weights and ML Python runtime in the MedAI checkout instead
of duplicating multi-gigabyte research assets inside the launcher.

## Application behavior

- Binds only to `127.0.0.1`; if the preferred port is occupied, it selects the
  next free localhost port without sharing the listening socket.
- Opens the same responsive UI in desktop and web modes.
- Enables Brain and Wrist only when scripts, active registry roles, weights,
  and a Python runtime resolve locally.
- Shows Anatomy as blocked and Medical5/Tumor as legacy instead of exposing
  rejected/deprecated models.
- Serializes inference jobs to prevent concurrent GPU/CPU model contention.
- Persists job status and artifacts across app restarts.
- Uses a per-process random session token for state-changing HTTP requests.
- Adds CSP, clickjacking, MIME-sniffing, referrer, and no-store headers.
- Stops active child inference processes during clean application shutdown.

## DICOM and TIFF ingestion

Accepted formats are DICOM (`.dcm`, `.dicom`), TIFF (`.tif`, `.tiff`), JPG,
PNG, BMP, and WebP. `dashboard/normalize_uploads.py` normalizes all inputs to
metadata-free 8-bit PNG before the existing OpenCV inference pipelines run.

The adapter supports:

- DICOM modality LUT and VOI/window LUT when present;
- MONOCHROME1 inversion;
- grayscale and RGB-like pixel arrays;
- multi-frame DICOM and multi-page TIFF;
- 16-bit TIFF scaling without integer wraparound;
- EXIF orientation for ordinary raster images;
- frame/pixel/file-size limits against decompression and memory abuse;
- pydicom 3.0.2 pixel-data plugins for JPEG/JPEG-LS/JPEG 2000/RLE decoding.

Raw uploads live only in a private staging directory. After normalization,
the app deletes staging and retains a manifest containing input index, format,
SHA-256, non-identifying rendering fields, and output filenames. It never
retains PatientName, PatientID, StudyInstanceUID, SeriesInstanceUID, or
SOPInstanceUID in the manifest.

## Verification evidence

- 53/53 repository unit/regression tests passed.
- Governed smoke preflight passed for imports, sources, JSON config, and every
  active model registry weight.
- Synthetic 16-bit multi-page TIFF test passed.
- Synthetic multi-frame DICOM test passed, including MONOCHROME1 inversion
  and absence of synthetic PatientName/PatientID from the manifest.
- Synthetic compressed-DICOM tests passed for RLE Lossless, JPEG-LS Lossless,
  and JPEG 2000 Lossless encode/decode paths.
- End-to-end HTTP DICOM upload to Brain inference completed on CPU with return
  code 0 and 14 artifacts. The raw DICOM count after normalization was zero.
- Browser QC passed at 1440 px and 390 px widths: four module cards, two ready
  modules, no horizontal overflow, and no console errors.
- The built executable reported `desktop=true`, Brain/Wrist ready, all six
  input families, matching file version/checksum, and shut down cleanly.

## Reproduction

```powershell
# Web
.\dashboard\run_dashboard.ps1

# Build Windows executable
.\dashboard\build_app.ps1

# Full engineering gate
.\run_medai_checks.ps1
```

## Open gates

Engineering support for DICOM input is not formal de-identification
validation. Representative real-world files across scanner vendors and
transfer syntaxes, institution-specific privacy review, adversarial/malformed
DICOM testing, qualified-expert ground truth, and independent external
clinical validation remain open. The app must not be used to diagnose,
exclude disease, or direct treatment without qualified clinician review.
