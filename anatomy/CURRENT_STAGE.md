# MedAI Anatomy Current Stage

Updated: 2026-09-01

## Current state

**Stage 3.5 experimental tooling ready — no active model**

An Anatomy v9 upgrade run is now in progress. Its fracture detector trains on
FracAtlas v7 plus all 20,327 GRAZPEDWRI-DX images while preserving the existing
source splits. The build audit covers 24,323 source images, confirms zero exact
content overlap across splits, and confirms zero GRAZ patient overlap across
train/validation/test. Only train and validation are hardlinked into the v9
training tree; the 513-image FracAtlas and 3,775-image GRAZ test cohorts remain
outside it until the locked post-training evaluation.

The separate MURA v1.1 ZIP-streaming trainer is implemented and tested for
study-level abnormality plus seven-region anatomy classification. Full MURA
training is waiting for the previously audited `MURA.zip` attachment to return
to a readable path. MURA is not mixed into fracture-localization labels.

Both completed FracAtlas candidates are governed as rejected engineering
artifacts:

| Candidate | QC score | Held-out localization recall | Image sensitivity | Image specificity | Decision |
|---|---:|---:|---:|---:|---|
| v7 baseline | 6.5/10 | 0.2901 | 0.6032 | 0.9311 | DO NOT REGISTER / DO NOT PROMOTE |
| v8 context crop | 6.7/10 | 0.2609 | 0.7143 | 0.9000 | DO NOT REGISTER / DO NOT PROMOTE |

v8 reduced image-level false negatives from 25 to 18, but increased false
positives from 31 to 45 and made localization metrics slightly worse. It has
therefore been registered only under `candidate_models`, never
`active_models`. The experimental assistant exists to make false-negative and
localization review reproducible; it does not repair or conceal the failure.

## What is ready

- Traceable FracAtlas dataset build and archive checksum.
- Exact-hash split isolation and invalid-image checks.
- Reproducible training scripts for the completed experiments.
- Frozen held-out technical evaluation and operating-point reports.
- Automated context-crop geometry regression tests.
- Shared capability audit and future expert-review metrics adapter.
- Local experimental inference with technical input checks, box-derived review
  heatmaps, review panels, immutable model identity, and case summaries.
- Web/Desktop DICOM and TIFF ingestion through metadata-free PNG normalization.
- Case QA, expert-review pack, validated feedback import, and clinical-metrics
  tooling at the same platform level as Brain and Wrist.

## What blocks Brain/Wrist workflow parity

1. Localization recall and image-level safety gates failed.
2. Patient/study-level split isolation cannot be proven from source metadata.
3. No independent patient/study-grouped external cohort exists.
4. Technical radiograph checks exist, but body-region identity is still marked
   `UNVERIFIED`; no validated region classifier or subgroup calibration exists.
5. No clinician-guided false-negative/label review is available.
6. No candidate may move from `candidate_models` to `active_models` until a new
   model passes the predeclared performance gates.

## Safe next development route

- Freeze the current test split and do not tune further against it.
- Obtain a new external cohort with patient/study identifiers and license.
- Perform clinician-guided review of small-fracture false negatives and labels.
- Train a region-aware/two-stage candidate using train/validation only.
- Predeclare subgroup and promotion gates before one locked external test.

These first four engineering steps are implemented by Anatomy v9. The active
registry remains unchanged while training/evaluation is incomplete.

Anatomy remains research engineering only and must not be presented as an
active fracture-screening workflow.
