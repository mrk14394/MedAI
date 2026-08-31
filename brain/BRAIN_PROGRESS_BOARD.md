# Brain Progress Board

Current stage summary: see `brain/CURRENT_STAGE.md`.

## DONE

- brain/ has been promoted to the main brain workflow path.
- brain detection dataset was extracted and cleaned.
- mixed detect/segment labels were converted into clean YOLO box labels.
- a new brain localization detector was trained successfully.
- the upgraded brain detector assistant now uses the stronger detector weights.
- detector-side workflow includes:
  - review-needed logic
  - domain guard
  - anatomical guard
  - non-GradCAM explainability
- the brain classifier branch was created.
- a classifier smoke training run was completed.
- a classifier checkpoint now exists.
- native classifier Grad-CAM fallback works.
- detector to classifier stage-2 support is already wired in.
- report generation and scan history already work.
- non-clinical visual QA template is ready.
- expert review pack builder is ready.
- expert review pack has been generated for the latest brain run.
- clinical review pack has been generated and grouped by clinician-friendly readiness labels.
- test runner is ready and has been tested on the latest brain session.
- the full Grad-CAM runtime checklist is documented.
- Fix #3: GradCAM output repaired (save_gradcam wired correctly).
- Fix #4: min_detector_confidence_percent lowered to 20.0.
- Fix #1: Detector retrained on merged dataset (6170 train images), YOLO11n→mAP50 0.942.
- Fix #2: Classifier retrained on merged dataset (+12064 images), test acc 98.4%.
- Both new model paths wired into brain_baseline5_combined_assistant_config.json.
- bbox dataset merged: +4026 train, +412 valid; class remap pituitary 3→2.
- Epic+CSCR hospital dataset merged into classifier dataset.
- YOLO11s training initiated on merged detection dataset (2026-06-06).
- BraTS labels fixed: tumor_core mask (NCR+ET, no edema) replaces whole-tumor mask (2026-06-08).
- brain_merged_v4s trained 80 epochs on fixed labels (2026-06-08).
- Central model registry created: `shared/MODEL_REGISTRY.json` + `shared/model_registry.py` (2026-06-08).
- All 4 brain pipelines updated to read model path from registry — no more hardcoded paths (2026-06-08).
- Active model for all pipelines set to `brain_merged_v3s` (best mAP50-95: 0.727).
- GradCAM fix for `detect_localize_classify_brain_assistant_baseline5.py` (2026-06-08): broken classifier path fixed, model registry wired for both detector (`brain_detection_primary`) and classifier (`brain_classification_primary`). Classifier entries added to MODEL_REGISTRY.json.
- `brain_resnet18_epic_merged` added to MODEL_REGISTRY.json as `brain_classification_primary` active role.
- `brain_local_assistant_upgraded.py` + `detect_localize_brain_assistant_upgraded.py` (2026-06-08): `explainability_mode` switched to `"gradcam"`, registry fallback added for both detector and classifier paths, all Desktop/MedAi+Chiron output paths fixed to MedAI_Workspace.
- Full pipeline audit + cleanup (2026-06-08): all 8 active inference scripts + 3 config JSON files now using MODEL_REGISTRY. Stale Desktop/medical5 paths removed. `brain_multiclass_local_assistant_config.json` model_selector cleaned. ONNX fallback paths in multiclass scripts tied to active registry model. Config_file default fixed from nonexistent `medical5_local_assistant_config.json` → `brain_multiclass_local_assistant_config.json`. Both classifier scripts (`brain_classifier_local.py`, `run_local_brain_classifier.py`) wired to registry. `detect_localize_brain_assistant_v1.py` marked deprecated.
- Full Desktop path sweep (2026-06-08): all remaining `C:\Users\USER\Desktop\MEDAI` / `Desktop\MedAI` references removed from training PS1 scripts (4 files), dataset setup scripts (4 files), docs (BRAIN_LOCALIZATION_NEXT_STEP.md, expert_review_pack README, CURRENT_STAGE.md, MEDAI_CAPABILITIES_AND_STAGE.md, workspace CLAUDE.md). All now point to `D:\MedAI_Workspace\MedAI\`.
- `load_config()` in `brain_classifier_local.py` and `run_local_brain_classifier.py` fixed (2026-06-08): `_note_*` key filter + registry fallback for model_path.
- Stage 3.4 — `feedback_import.py` built and re-tested (2026-07-22): reads filled `clinical_review_template.csv`, splits into accept/reject/uncertain/not_reviewed/unknown bins, emits outcome CSVs plus a console summary. Runner: `run_feedback_import.ps1`.
- Stage 3.5 tooling (2026-08-31): shared clinical-metrics engine + Brain runner now produce versioned JSON/Markdown, checksum the expert CSV, preserve undefined metrics, and refuse overwrite. Five Brain Stage 3 regression tests and shared metric tests pass. Expert-derived metric values remain pending.

## READY TO REVIEW

These items can be checked now without making clinical claims:

- Review whether model boxes are visually plausible.
- Review whether heatmap/attention overlays are readable.
- Mark obvious failure modes such as boxes outside the brain, text overlays, borders, jaw/neck regions, or non-MRI screenshots.
- Keep all outputs as AI-assisted findings only.

Files to use:

- validation/brain_visual_qa_template.csv
- validation/BRAIN_VISUAL_QA_GUIDE.md
- validation/expert_review_pack/README_FOR_EXPERT_REVIEW.md
- brain/scripts/run_test.py
- brain/run_test.ps1

## LATEST ENGINEERING QA SNAPSHOT

Latest checked session: BRAIN-LOCAL-DEMO/20260722_021041

- Total cases: 85
- Test pass: 0
- Usable for review: 27
- Tune required: 32
- No-finding engineering check: 26
- MOA analogy: 0 tight, 27 usable, 30 noisy, 28 unstable/off-target risk

This snapshot is test check only, not clinical validation.

## TRAINING HISTORY

### Detector — YOLO11s · brain_merged_v4s (2026-06-08)
- Dataset: 1884 train / 335 val (BraTS label fix: tumor_core only, edema excluded)
- Best epoch: 62 | mAP50: 0.9365 | mAP50-95: 0.7090 | P: 0.9143 | R: 0.8977
- Per-class: glioma mAP50=0.854/mAP50-95=0.566 | meningioma 0.992/0.828 | pituitary 0.963/0.732
- BraTS label change: switched from whole-tumor mask (NCR+Edema+ET) → tumor_core (NCR+ET only)
- Glioma mAP50-95 lower than v3s due to tighter/more clinically accurate box targets
- Reserve model — not active by default, available as `brain_detection_reserve` in MODEL_REGISTRY

### Detector — YOLO11s · brain_merged_v3s_ext (2026-06-07)
- Continued training from v3s checkpoint
- Best epoch: 27 | mAP50: 0.9503 | mAP50-95: 0.7236

### Detector — YOLO11s · brain_merged_v3s (2026-06-07)
- Best epoch: 63 | mAP50: 0.9525 | mAP50-95: 0.7274
- **Current active model for all brain pipelines** (see MODEL_REGISTRY.json)

### Detector — YOLO11s · brain_merged_v2s (2026-06-06)
- Best epoch: 72 | mAP50: 0.9349 | mAP50-95: 0.7234
- Superseded by v3s

### Detector — YOLO11n · brain_merged_v2 (2026-06-06)
- Dataset: 6170 train / 1024 valid (merged bbox dataset)
- mAP50: 0.942 | mAP50-95: 0.736 | Recall: 0.880 | Precision: 0.929
- box_loss final: 0.676 — confirmed YOLO11n ceiling
- **Active detector weights**: `shared/runs/detect/brain_merged_v2/weights/best.pt`

### Classifier — ResNet18 · brain_resnet18_epic_merged (2026-06-06)
- Dataset: +12064 images (Epic+CSCR hospital merge)
- Val accuracy: 99.34% | Test accuracy: 98.4%
- Per-class: glioma 96.4%, meningioma 97.4%, notumor 100%, pituitary 100%
- **Active classifier weights**: `shared/runs/classify/brain_resnet18_epic_merged/best_classifier.pt`

### Detector — YOLO11s · brain_merged_v2s (2026-06-06, IN PROGRESS)
- Baseline: yolo11s.pt (larger backbone vs yolo11n)
- Target: box_loss < 0.55, mAP50 > 0.96
- Same dataset as YOLO11n run

## ACTIVE

- main priority is still localization quality on real MRI cases.
- detector remains the primary workflow.
- stage-2 classifier is available, but still support-only.
- classifier explainability is currently using native Grad-CAM fallback.
- real-case tuning is still needed for:
  - confidence thresholds
  - review-needed rules
  - anatomical guard sensitivity
  - false negative reduction

## WAITING FOR EXPERT INPUT

These should wait for a radiologist, clinician, or qualified medical reviewer:

- true tumor / no-tumor confirmation.
- exact lesion/tumor ground truth location.
- primary tumor class or subtype.
- clinically acceptable false-negative tolerance.
- clinically acceptable false-positive workload.

## NEXT

### Near-term
1. Fill the visual QA template from the current case pack.
2. Prepare expert-reviewed labels when a clinician is available and send `clinical_review_template.csv`.
3. Once returned, run `feedback_import.py` and `run_clinical_metrics.ps1`; review exclusions and confidence intervals with the qualified reviewer.
5. Tune detector inference on that real-case pack.
6. Keep stage-2 classifier as support, not as the main decision path.

### After that
1. Install full `pytorch-grad-cam` runtime.
2. Compare native Grad-CAM vs jacobgil Grad-CAM on classifier outputs.
3. Keep the more clinically useful version.

### Later
1. Improve detector-classifier fusion logic.
2. Add more reliable subtype support.
3. Consider segmentation only after localization and classification support are stable.

## Main Rule

If there is a conflict between nicer explainability and safer detection workflow:
- choose safer detection workflow first.

If there is a conflict between classification and localization:
- choose localization first.

## Current Bottom Line

MedAI brain workflow has Stage 3.5 tooling and is ready for test check and expert review preparation.
It should still be treated as an AI-assisted prototype, not a diagnostic system.
Application packaging and DICOM/TIFF engineering verification are documented in `MEDAI_APP_RELEASE_2026-09-01.md`.
