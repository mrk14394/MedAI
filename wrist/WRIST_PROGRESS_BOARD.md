# Wrist Progress Board

Updated: 2026-07-22

## Done

- Audited all 29,014 Wrist v4 files by SHA-256.
- Found 500 exact duplicate files, including 205 duplicate groups crossing splits.
- Confirmed cross-split duplicate labels agree; the defect is leakage, not contradictory fracture truth.
- Built exact-hash intermediate `datasets/wrist_merged_v5_clean` without modifying v4.
- Rejected v5 for training after a second-pass identity audit found 689 source/patient groups crossing splits despite different augmentation hashes.
- Built approved candidate `datasets/wrist_merged_v6_group_clean`:
  - train: 17,940 images
  - valid: 4,936 images
  - test: 5,638 images
  - exact hashes, known Roboflow source identities, legacy Wrist patient prefixes, and GRAZ patient IDs are isolated by split
  - 868 polygon instances normalized to bounding boxes
  - provenance manifest and audit summary retained
- Added a reproducible evaluator with mAP, sensitivity, specificity, normal FP/image, and localization metrics.
- Recorded v4 on the v6 group-isolated test split (historical/contaminated ceiling reference):
  - P 0.8966, R 0.8284, mAP50 0.9030, mAP50-95 0.5214
  - threshold 0.10: sensitivity 0.9687, specificity 0.9115, normal FP/image 0.1201
  - this is not an unbiased baseline because v4 learned from some related identities
- Upgraded local workflow:
  - explicit CLI values correctly override JSON configuration
  - child-process exit codes propagate
  - model name/hash and full run manifest are saved
  - Wrist input-domain guard is flag-only (no silent suppression)
  - Brain-style 2x2 original/finding/non-GradCAM/Grad-CAM panels are saved
  - ordered `00_visual_review` through `04_gradcam` folders support rapid review
  - box-derived heatmaps use visible clinical segments; detector Grad-CAM is detection-conditioned and separately labelled
  - no-retained-finding cases are explicitly labelled and never shown as pseudo-attention
  - Grad-CAM visual QC records attention concentration near the explained finding and requires at least 0.70 for `PASS`
  - Excel reports open on a styled, filterable Image Summary sheet
  - no-finding cases use `NO_MODEL_ATTENTION`, not unstable attention
  - unreadable/failed cases remain visible in the report
- Added Wrist engineering QA, clinical review-pack builder, and validated expert-feedback import.
- Added ground-truth failure exclusion, current-NumPy AUC handling, fallback-honesty, attention-concentration, and 2x2 visual-layout checks; nine automated regression tests now pass.
- Added an acceptance watchdog that evaluates `best.pt` after successful training without changing the active registry.
- Completed Wrist v6 training (100/100 epochs) and frozen held-out evaluation on 2026-07-27.
- Rejected Wrist v6: mAP50-95 0.4410 and sensitivity 0.9169 at specificity 0.9027 failed the predeclared no-regression gates; registry unchanged.
- Added shared Stage 3.5 expert-review metrics runner with checksummed, non-overwriting JSON/Markdown output.

## Active

- `wrist_v5_clean_yolo11s` was stopped during epoch 1 and marked rejected.
- `wrist_v6_group_clean_yolo11s` completed and was rejected after held-out evaluation.
- Active local rollback model remains `wrist_merged_v4`; its historical evidence is contaminated and cannot support a clinical claim.

## Promotion gates for v6

All are required; mAP50 alone is not sufficient.

1. No exact image-content overlap across train/valid/test.
2. No corrupt images or invalid labels in Ultralytics scan.
3. v6 must be evaluated on its untouched group-isolated test split.
4. Technical targets against a v4 reference re-evaluated on the same v6 test split:
   - mAP50-95 must not regress materially
   - sensitivity at specificity >= 0.90 must improve or remain within a predeclared tolerance
   - normal false positives per image must not increase materially
   - localization recall/precision trade-off must be documented
5. End-to-end assistant, QA, review pack, rollback, and model-registry checks must pass.
6. Expert review is required before any clinical-readiness claim.

## Current bottom line

Workflow tooling now matches Brain through Stage 3.5. Model evidence does not:
v6 failed promotion and v4 is a contaminated rollback reference. This remains
AI-assisted review software, not a diagnostic system.
