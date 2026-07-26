# Wrist Folder

## Purpose

This is the main MedAI folder for wrist fracture work.

This folder is intended for:
- wrist fracture detection
- review-needed workflow
- explainability overlays
- threshold and recall tuning
- CPU-friendly local deployment

## What To Use First

### Inference
Use:
- run_wrist_assistant_upgraded.ps1
- scripts\wrist_local_assistant_upgraded.py

This is the current main wrist assistant path.

### Reading a session

- Open `00_visual_review` first for the Brain-style 2x2 review image.
- Use `01_originals` to inspect the untouched radiograph.
- Use `02_ai_findings` for numbered boxes and confidence labels.
- Use `03_non_gradcam` for the readable box-derived attention aid.
- Use `04_gradcam` for detection-conditioned detector Grad-CAM. A no-retained-finding case explicitly says that no gradient heatmap was generated.
- Open the Excel report on `Image Summary` for filterable case-level review.

### Training / Tuning
Use these scripts as targeted tools, not as a giant monolithic pipeline:
- scripts\train_recall_focused.py
- scripts\train_highres_recall.py
- scripts\clinical_threshold_analysis.py
- scripts\eval_thresholds.py

## Current Priority

1. Keep localization stable
2. Reduce false negatives carefully
3. Tune precision so review workload stays practical
4. Improve confidence and explainability quality without overcomplicating the workflow

## Practical Rule

If you are not sure where to start for wrist work, start here:
- run_wrist_assistant_upgraded.ps1
- wrist_local_assistant_config.json
