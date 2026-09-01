# MedAI parity development report

**Date:** 2026-08-31; Anatomy workflow follow-up 2026-09-01 (Asia/Bangkok)
**Scope:** Brain, Wrist, Anatomy, Tumor legacy, CHIRON, and Dashboard
**Method:** repository/artifact audit, capability contract, regression tests,
governed smoke preflight, and non-clinical Brain QA refresh
**Skill used:** `bio-orchestrator`

## Executive result

| Module | Tooling status | Evidence status | Capability score | Governance decision |
|---|---|---|---:|---|
| Brain | Stage 3.5 tooling ready | Expert ground truth absent | 9/12 | Active research workflow; not clinical-grade |
| Wrist | Stage 3.5 tooling ready | v6 failed promotion; expert review absent | 9/12 | Keep v4 as contaminated rollback only; do not promote v6 |
| Anatomy | Stage 3.5 experimental tooling ready | v7 and v8 failed promotion; expert review absent | 9/12 | v8 candidate role only; no active promotion |
| Tumor/Medical5 | Legacy compatibility | Deprecated low-performance model | N/A | Superseded by Brain; excluded from parity target |

Brain, Wrist, and Anatomy now have the same workflow-tooling level through
feedback import and expert-review metrics generation. They do not have equal
model performance or clinical evidence. Anatomy is exposed only as an
experimental workflow; tooling parity does not repair its failed localization
and safety gates.

## Methods

1. Resolved both public project paths to the same source of truth:
   `D:/MedAI_Workspace/MedAI`.
2. Preserved the existing dirty worktree; no reset, checkout, deletion, model
   promotion, or threshold change was performed.
3. Compared stage documents against model weights, training results, frozen
   evaluation summaries, inference sessions, and test code.
4. Ran every existing suite, added missing Brain/shared/feedback tests, and
   created one common verification command.
5. Added an explicit capability contract so tooling and clinical evidence are
   reported separately.
6. Refreshed Brain non-clinical QA for the existing July session without
   rerunning inference or changing configuration.

## Evidence-backed status

### Brain

- Active detector: `brain_merged_v3s`; active classifier:
  `brain_resnet18_epic_merged`. Registry references and weight files resolve.
- Stage 3.1-3.5 tooling exists: QA, review pack, ground-truth template, strict
  feedback import, and versioned clinical metrics.
- Refreshed session `BRAIN-LOCAL-DEMO/20260722_021041` contains 85 cases:
  27 review-usable, 32 tuning-required, 26 no-finding context checks, and zero
  engineering `TEST_PASS` cases.
- The 85-case result is engineering QA only and contains no qualified expert
  ground truth.

### Wrist

- Workflow tooling now matches Brain through Stage 3.5.
- Clean v6 training completed 100 epochs and was evaluated once on the frozen
  5,638-image test split.
- v6 was correctly rejected: mAP50-95 0.4410, sensitivity 0.9169 at
  specificity 0.9027, versus the same-split contaminated v4 reference of
  0.5214 and 0.9687 respectively.
- The active `wrist_merged_v4` role is a rollback mechanism, not clean clinical
  evidence. No model promotion was made.

### Anatomy

- v7 QC score: 6.5/10; held-out localization recall 0.2901.
- v8 context-crop QC score: 6.7/10; localization recall decreased to 0.2609.
- v8 improved image sensitivity from 0.6032 to 0.7143 but increased false
  positives from 31 to 45 and did not solve localization.
- v7 remains unregistered. v8 is registered under `candidate_models` only with
  `DO_NOT_PROMOTE`; no active Anatomy role was created.
- Experimental local inference, technical/region-unverified input guard,
  case-level QA, review pack, strict feedback import, and clinical metrics are
  available for reproducible expert error analysis.

### Supporting services

- CHIRON safety-checklist tests pass; it remains a workflow assistant and does
  not diagnose, prescribe, or calculate doses.
- Dashboard tests pass and it remains local-only. Anatomy is selectable with an
  `experimental` status and cannot be mistaken for an active/promoted model.

## Implemented improvements

- Shared expert-review metrics with sensitivity, specificity, precision, NPV,
  FNR, FPR, accuracy, balanced accuracy, F1, ROC-AUC, average precision, and
  Wilson 95% intervals.
- Strict handling of missing/uncertain/invalid expert labels; undefined metrics
  remain not-estimable instead of being replaced by zero.
- Brain, Wrist, and Anatomy feedback import validates schemas and allowed values,
  rejects duplicate identities, records source SHA-256, writes summaries, and
  refuses overwrite.
- Brain, Wrist, and Anatomy Stage 3.5 PowerShell runners.
- Machine-readable capability contract plus generated JSON/Markdown audit.
- Active model-registry role/weight validation and safer research-only wording.
- Governed smoke preflight updated from legacy Tumor-centric checks to current
  Brain/Wrist/shared tooling.
- Common `run_medai_checks.ps1` entry point and updated stage documentation.

## Verification results

`run_medai_checks.ps1` passed end to end:

| Suite | Passed |
|---|---:|
| Shared metrics, audit, registry | 12 |
| Brain Stage 3 | 7 |
| Wrist workflow and feedback | 12 |
| Anatomy geometry and experimental workflow | 9 |
| CHIRON safety workflow | 3 |
| Dashboard security/routing | 17 |
| **Total** | **60** |

The smoke preflight also imported OpenCV, NumPy, pandas, openpyxl, and
Ultralytics; loaded all governed configs; and resolved every active registry
role to an existing local weight.

Runtime used for the final common suite:

- Python 3.12.13
- OpenCV 4.13.0
- NumPy 2.4.4 from the shared MedAI dependency path
- pandas 3.0.1
- Ultralytics 8.4.43

## Reproducibility

Run all non-training checks and refresh the parity report:

```powershell
Set-Location 'D:\MedAI_Workspace\MedAI'
.\run_medai_checks.ps1
```

Generate expert-review metrics only after a qualified reviewer completes the
CSV:

```powershell
.\brain\run_clinical_metrics.ps1 -InputCsv 'path\to\completed_brain_review.csv'
.\wrist\run_feedback_import.ps1 -InputCsv 'path\to\completed_wrist_review.csv'
.\wrist\run_clinical_metrics.ps1 -InputCsv 'path\to\validated_wrist_expert_feedback.csv'
```

Key evidence SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| `shared/MODEL_REGISTRY.json` | `A345817AAE8B6A4B06D497D4390946EBC1A366BD4586631B2B9B08C55BB71024` |
| `configs/medai_capability_contract.json` | `82B9DFEE56FAAC014482E15C3EE67918918011874121E896FB5E2B61F8B8096E` |
| Brain July QA summary | `13BF76E4E149710CF877161C327992B54CDC48A7C3DDB60D8155391B5C962532` |
| Wrist v6 held-out summary | `55A87BFF07907ED7794C2A1DFECABEAFDE8004C4366B63F0AFA57C84BE22FA25` |
| Anatomy v8 held-out summary | `3B57A89159EC2CA5DB2A62B08CB7C32AAB0A08E31B43F6C4AAB306789710E5DC` |

## Remaining hard gates

Deployment follow-up (2026-09-01): the local web/Windows application now
implements DICOM/TIFF ingestion, metadata-free PNG normalization, raw-staging
deletion, and a non-identifying input manifest. Synthetic multi-frame DICOM,
16-bit/multi-page TIFF, and an end-to-end DICOM-to-Brain inference run passed.
This is engineering verification only; formal de-identification validation and
institutional privacy review remain open.

All active imaging modules still need qualified expert ground truth,
independent patient/study-grouped external validation, and a validated
DICOM/privacy/anonymization path. Anatomy additionally needs a new external
cohort and a model that passes localization/safety gates before review-pack or
active-inference parity is appropriate.

These gates require new data and qualified clinical review; engineering code
alone cannot safely satisfy them.

## Local references

- `MEDAI_CAPABILITY_AUDIT.md`
- `brain/CURRENT_STAGE.md`
- `wrist/CURRENT_STAGE.md`
- `wrist/WRIST_V6_PROMOTION_DECISION.md`
- `anatomy/CURRENT_STAGE.md`
- `anatomy/ANATOMY_FRACATLAS_V8_CONTEXT_QC.md`
- `analysis_log.md`
