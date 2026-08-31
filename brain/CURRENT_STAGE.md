# MedAI Brain Current Stage

## Current Stage

MedAI brain is currently in:

**Stage 3.5: Clinical Metrics Tooling Ready (Evidence Pending)**

This means the project has a structured review pack, validated feedback-import
path, and a versioned clinical-metrics report generator. No expert-completed
ground truth has been returned, so no clinical metrics or clinical-grade claim
exists yet.


## Stage 3 Progress

- Stage 3.1 Case selection: complete.
- Stage 3.2 Clinical review pack creation: complete.
- Stage 3.3 Expert ground-truth template: complete.
- Stage 3.4 Feedback import: **complete** — `scripts/feedback_import.py` + `run_feedback_import.ps1` built and tested.
- Stage 3.5 Clinical metrics tooling: **complete** — shared audited calculator + `run_clinical_metrics.ps1`; evidence/report remains pending a filled expert CSV.

Clinical review pack:

`brain/validation/clinical_review_pack`

Key files:

- `README_FOR_CLINICAL_REVIEW.md`
- `clinical_review_template.csv`
- `cases_by_readiness/`

## What Is Already Working

- Local brain detector training completed.
- Brain detector weights are usable locally.
- Upgraded brain assistant runs from the brain folder.
- AI-assisted output report is generated.
- Scan history output folder is generated automatically.
- Custom non-GradCAM heatmap mode exists.
- Native classifier Grad-CAM fallback exists.
- Stage-2 classifier support is wired in, but still support-only.
- Test runner exists for non-clinical quality checks.
- Expert review pack can be generated later for clinician/radiologist review.
- Expert-review metrics can be generated without changing model weights, thresholds, or the registry.
- Brain Stage 3 behavior now has a dedicated automated regression suite.
- **GradCAM output fix wired (Fix #3).**
- **Classifier confidence fix applied (Fix #4, min_detector_confidence_percent=20.0).**
- **Active detector: YOLO11s `brain_merged_v3s` (mAP50=0.9525, mAP50-95=0.7274).**
- **Classifier upgraded to ResNet18 trained on merged dataset (test acc 98.4%, Fix #2).**
- **Config updated: both model paths point to new weights.**
- **YOLO11s `brain_merged_v4s` is available as the reserve model.**

## Latest Test Snapshot

Latest checked session:

`BRAIN-LOCAL-DEMO / 20260722_021041`

Total cases: 85

- Test pass: 0 cases
- Usable for review: 27 cases
- Tune required: 32 cases
- No-finding engineering check: 26 cases
- MOA buckets: 0 tight, 27 usable, 30 noisy, 28 unstable/off-target risk

MOA-style analogy:

- 1-2 MOA: clean model behavior
- 2-3 MOA: usable but needs review
- 4-6 MOA: noisy and needs tuning
- >6 MOA: unstable or likely off-target

This is an engineering analogy only, not a clinical accuracy claim.

Doctor-facing wording is also exported in the test CSV:

- Ready for clinician review
- Clinician review advised; technically usable
- Technical tuning recommended before clinical review
- No AI-assisted finding; image/context review advised

Use MOA wording only inside the engineering/debug workflow.
Use the doctor-facing labels when preparing material for medical review.

## What We Can Improve Now Without a Doctor

- Reduce false-positive boxes.
- Improve anatomical/domain guards.
- Clean visualization so results are easier to read.
- Improve confidence thresholds.
- Compare custom heatmap vs Grad-CAM modes.
- Improve CPU/local performance.
- Build better test reports for later expert review.

## What Needs Medical Expert Later

- True tumor / no tumor ground truth.
- Exact lesion boundaries or accepted bounding boxes.
- Clinical subtype confirmation.
- Acceptable sensitivity / specificity tradeoff.
- Whether a finding is clinically meaningful.

## Current Priority

1. Make localization more stable.
2. Reduce obvious off-target detections.
3. Keep classifier as support only.
4. Keep all outputs as AI-assisted findings.
5. Prepare clean review material for medical experts.

## Simple Next Commands

Run a non-clinical test check:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_test.ps1
```

Import expert feedback once the filled CSV is returned:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_feedback_import.ps1
# or with explicit path:
.\run_feedback_import.ps1 -InputCsv "validation\clinical_review_pack\clinical_review_template.csv"
```

Build the versioned metrics report from the completed expert CSV:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_clinical_metrics.ps1 -InputCsv "path\to\completed_clinical_review_template.csv"
```

Undefined metrics remain not-estimable; the tool does not replace them with zero.

## Clinical Safety Rule

MedAI must assist medical personnel only.
It must not present output as a final diagnosis.
Human clinical review is always required.
