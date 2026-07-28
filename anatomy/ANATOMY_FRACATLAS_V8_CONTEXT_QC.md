# FracAtlas v8 Context-Crop Candidate — Post-training QC

**QC date:** 2026-07-28 (Asia/Bangkok)

**Run:** `shared/runs/detect/fracatlas_v8_context_yolo11s`

**Decision:** **DO NOT REGISTER / DO NOT PROMOTE**

**Honest QC score:** **6.7/10** (required acceptance score: 9.3/10)

## Executive decision

Train-only context-crop augmentation improved validation metrics and improved
held-out image-level sensitivity, but it did not improve held-out fracture-box
localization. At the selected operating point, false negatives decreased from
25 to 18 while false positives increased from 31 to 45. Detection recall,
mAP50, and mAP50-95 were all slightly worse than the v7 baseline.

This is a useful experimental result: fracture-context crops can increase
case-level sensitivity, but the current approach trades away specificity and
does not solve localization. The checkpoint must remain a local engineering
artifact and must not enter the model registry or support a clinical claim.

## Intervention and leakage controls

- All 924 publisher boxes were audited against metadata and Pascal VOC.
- No invalid boxes, count mismatches, or derived-label byte mismatches were
  found.
- EXIF orientation was verified against the decoder; no coordinate correction
  was required.
- At input size 768, 358/924 boxes have a dimension below 32 pixels and
  179/924 have area below 32 x 32 pixels.
- One deterministic context crop was added for each of 574 fracture-positive
  training images, creating 574 crops containing 764 boxes.
- Validation and test images/labels remained byte-identical to v7.
- The test split was not used for pilot selection or full-run tuning.
- The frozen test was evaluated once after the full run completed.

## Pilot gate

The 40-epoch pilot passed all predeclared validation gates.

| Metric | Required | Pilot best |
|---|---:|---:|
| Recall | >= 0.18 | 0.3517 |
| mAP50 | >= 0.22 | 0.3483 |
| mAP50-95 | >= 0.075 | 0.1386 |

## Full training audit

| Item | Result |
|---|---:|
| Architecture | YOLO11s, one class (`fracture`) |
| Completed epochs | 100/100 |
| Input size / batch | 768 / 8 |
| Best validation epoch | 86 |
| Best validation precision | 0.6701 |
| Best validation recall | 0.4464 |
| Best validation mAP50 | 0.4748 |
| Best validation mAP50-95 | 0.2019 |
| Final validation mAP50-95 | 0.1942 |
| Best / final validation box loss | 0.7665 / 0.7982 |

Validation mAP50-95 declined approximately 3.8% from the best epoch to the
final epoch. The best checkpoint was preserved and used for held-out testing.

## Frozen held-out test

The unchanged test split contains 513 images: 63 fracture-positive, 450
non-fracture, and 69 annotated fracture instances.

### Detection/localization comparison

| Metric | v7 baseline | v8 context | Direction |
|---|---:|---:|---|
| Precision | 0.5407 | 0.7969 | Improved |
| Recall | 0.2901 | 0.2609 | Worse |
| mAP50 | 0.3202 | 0.3135 | Worse |
| mAP50-95 | 0.1231 | 0.1194 | Worse |

The v8 validation mAP50-95 was 0.2019, but held-out mAP50-95 was 0.1194,
approximately 40.8% lower. This generalization gap prevents promotion.

### Image-level operating point

Both candidates selected confidence 0.05 using the predefined rule: maximum
sensitivity with specificity at least 0.90.

| Metric | v7 baseline | v8 context | Direction |
|---|---:|---:|---|
| TP / FP / TN / FN | 38 / 31 / 419 / 25 | 45 / 45 / 405 / 18 | More findings and more false alarms |
| Sensitivity | 0.6032 | 0.7143 | +0.1111 |
| Specificity | 0.9311 | 0.9000 | -0.0311 |
| Precision | 0.5507 | 0.5000 | Worse |
| Negative predictive value | 0.9437 | 0.9574 | Improved |
| Balanced accuracy | 0.7671 | 0.8071 | Improved |
| Normal-image false detections/image | 0.0844 | 0.1444 | Worse |

The sensitivity improvement is meaningful for engineering research, but it is
not enough to compensate for unchanged localization and increased false alarms.

## Visual review

The normalized object-detection confusion matrix still shows approximately 68%
of true fracture instances assigned to background at the evaluator's matching
point. In the reviewed held-out mosaic, the small fracture in
`IMG0003628.jpg` remained missed, matching the quantitative localization
failure. The candidate therefore does not meet the Brain module's visual review
or evidence standard.

No heatmap should be presented as evidence of fracture localization for this
candidate. A readable heatmap would improve presentation, not the missed-box
failure.

## Scorecard

| Domain | Score | Maximum | Finding |
|---|---:|---:|---|
| Provenance, license, archive integrity | 1.7 | 2.0 | Strong traceability; patient IDs unavailable |
| Split and evaluation rigor | 1.0 | 1.5 | Frozen held-out test; no patient/external split |
| Detection and localization | 0.7 | 2.0 | Held-out localization did not improve |
| Image-level safety | 1.0 | 1.5 | Sensitivity improved; specificity/FP burden worsened |
| Visual review/readability | 0.5 | 1.0 | Standard plots readable; reviewed small fracture missed |
| Reproducibility and versioning | 0.9 | 1.0 | Checksums, frozen split, config, and weights hash recorded |
| Software and operations | 0.9 | 1.0 | Builder, evaluator guard, training script, and tests |
| **Total** | **6.7** | **10.0** | **Below 9.3 acceptance threshold** |

Failed localization, patient-level isolation, external validation, and
clinician review remain hard gates regardless of aggregate score.

## Safe next step

1. Do not tune another candidate against this test split.
2. Obtain a new patient/study-grouped external test cohort with explicit
   provenance and license before another final comparison.
3. Use training/validation only for region-aware models or routing; hip and
   shoulder currently have only 10 positive images each across the included
   dataset and cannot support reliable standalone claims.
4. Perform clinician-guided false-negative and label review, especially for
   small fractures.
5. Evaluate a two-stage detector plus crop classifier or segmentation approach
   on nested validation folds.
6. Add the Brain-style review panel only after localization gates pass.

## Evidence

- Dataset provenance:
  `datasets/fracatlas_v8_context_yolo/provenance.json`
- Full training:
  `shared/runs/detect/fracatlas_v8_context_yolo11s/results.csv`
- Best checkpoint:
  `shared/runs/detect/fracatlas_v8_context_yolo11s/weights/best.pt`
- Held-out summary:
  `anatomy/evaluations/fracatlas_v8_context_yolo11s_test/evaluation_summary.json`
- Operating-point table:
  `anatomy/evaluations/fracatlas_v8_context_yolo11s_test/operating_points.csv`
- Visual evaluation:
  `anatomy/evaluations/fracatlas_v8_context_yolo11s_test/ultralytics`

The evaluated checkpoint SHA-256 is
`061dcc10f9f720b202c80599b6ea9fdeb3ebf8fa6eeb6bdb0eb737ebea494ce2`.
