# FracAtlas v7 Anatomy Baseline — Post-training QC

**QC date:** 2026-07-27 (Asia/Bangkok)

**Run:** `shared/runs/detect/fracatlas_v7_yolo11s`

**Decision:** **DO NOT REGISTER / DO NOT PROMOTE**

**Honest QC score:** **6.5/10** (required acceptance score: 9.3/10)

## Executive decision

The 100-epoch YOLO11s training run completed and produced a reproducible
engineering baseline. Dataset provenance, archive integrity, invalid-image
exclusions, and exact-hash split isolation were verified. The held-out results
are not strong enough for an active anatomy model: fracture localization recall
is 0.290, and the selected image-level operating point misses 25 of 63
fracture-positive test images. Patient/study-level split isolation also cannot
be proven from the publisher metadata.

The checkpoint must remain a local experimental artifact. It must not be added
to the model registry, presented as clinically validated, or used to change
clinical claims without independent validation and clinician review.

## Training audit

| Item | Result |
|---|---:|
| Architecture | YOLO11s, one class (`fracture`) |
| Completed epochs | 100/100 |
| Input size / batch | 768 / 8 |
| Best validation epoch | 95 |
| Best validation mAP50 | 0.38368 |
| Best validation mAP50-95 | 0.14629 |
| Final validation mAP50 | 0.36881 |
| Final validation mAP50-95 | 0.13537 |
| Best / final validation box loss | 0.81891 / 0.87564 |

Validation mAP50-95 declined approximately 7.5% from the best epoch to the
final epoch. The best checkpoint was preserved, so the held-out evaluation used
`best.pt`, not `last.pt`.

## Held-out test evaluation

The held-out split contains 513 images: 63 fracture-positive and 450
non-fracture images, with 69 annotated fracture instances.

### Detection/localization metrics

| Metric | Result |
|---|---:|
| Precision | 0.5407 |
| Recall | 0.2901 |
| mAP50 | 0.3202 |
| mAP50-95 | 0.1231 |

### Image-level operating point

The evaluator compared predefined confidence thresholds and selected confidence
0.05 as the maximum-sensitivity point with specificity at least 0.90.

| Metric | Result |
|---|---:|
| TP / FP / TN / FN | 38 / 31 / 419 / 25 |
| Sensitivity | 0.6032 |
| Specificity | 0.9311 |
| Precision | 0.5507 |
| Negative predictive value | 0.9437 |
| Balanced accuracy | 0.7671 |
| Normal-image false detections/image | 0.0844 |

The specificity is acceptable for an early engineering baseline, but the
sensitivity and localization recall are not acceptable for promotion. The
model misses 39.7% of fracture-positive images at the selected operating point.

## Dataset provenance and split integrity

- Source: FracAtlas v7, DOI `10.6084/m9.figshare.22363012.v7`
- License: CC BY 4.0
- Source archive SHA-256:
  `b67ec2d290a022b3dcf47f78e9a37f7edcc80592c0571f439355bf00bd9f0e23`
- Provider MD5: `fe9da2c7c285915ebee69dfdab8fd396` (verified)
- Source rows: 4,083
- Included images: 3,996
- Excluded invalid JPEGs: 87, all non-fracture
- Split counts: train 2,880; validation 603; test 513
- Exact SHA-256 overlap: train/validation 0; train/test 0;
  validation/test 0

The source metadata does not expose patient or study identifiers. Exact byte
duplicates are grouped, but multi-view images from one examination may cross
splits. Patient-level separation therefore cannot be claimed.

## Visual review

The generated validation plots and prediction mosaics are readable, but the
reviewed positive example included a small annotated fracture that the model
missed. The normalized confusion matrix also shows substantial
fracture-to-background error, consistent with the low held-out recall.

The candidate does not yet provide the Brain module's review standard:
side-by-side original image, detection overlay, readable confidence summary,
and validated attention/heatmap view. Adding a visually attractive heatmap
would not repair the underlying sensitivity or localization failure, so that
work is deferred until the model passes quantitative and clinician error review.

## Scorecard

| Domain | Score | Maximum | Finding |
|---|---:|---:|---|
| Provenance, license, archive integrity | 1.7 | 2.0 | Strong traceability; patient IDs unavailable |
| Split and evaluation rigor | 1.0 | 1.5 | Held-out test and hash isolation; no patient/external split |
| Detection and localization | 0.7 | 2.0 | Low recall and mAP |
| Image-level safety | 0.8 | 1.5 | 25/63 positive images missed |
| Visual review/readability | 0.5 | 1.0 | Basic plots readable; positive miss and no Brain-style panel |
| Reproducibility and versioning | 0.9 | 1.0 | Checksums, config, weights hash, and outputs recorded |
| Software and operations | 0.9 | 1.0 | Automated evaluator and QC; watcher completion check repaired |
| **Total** | **6.5** | **10.0** | **Below 9.3 acceptance threshold** |

This score is descriptive; the failed safety and validation hard gates override
any aggregate score.

## Promotion blockers

1. Held-out image sensitivity is 0.603 at the selected operating point.
2. Held-out localization recall is 0.290 and mAP50-95 is 0.123.
3. Patient/study-level split isolation cannot be proven.
4. No external validation cohort has been evaluated.
5. No clinician error review or label audit has been completed.
6. Anatomy/region input guarding, subgroup reporting, calibration, and the
   Brain-style visual review panel are not yet validated.

## Safe next iteration

1. Freeze this test split; do not tune repeatedly against it.
2. Obtain patient/study identifiers or a separate patient-grouped external test
   cohort with explicit license and provenance.
3. Audit false negatives and small-fracture labels with clinicians.
4. Improve positive sampling and region-aware training using only training and
   validation data.
5. Report hand, shoulder, leg, hip, and mixed-region performance separately.
6. Add anatomy input guards and calibration, then generate the Brain-style
   review panel for the next candidate.
7. Evaluate the next locked checkpoint once against predefined gates before
   considering registry entry.

## Evidence locations

- Training results: `shared/runs/detect/fracatlas_v7_yolo11s/results.csv`
- Best checkpoint: `shared/runs/detect/fracatlas_v7_yolo11s/weights/best.pt`
- Held-out summary:
  `anatomy/evaluations/fracatlas_v7_yolo11s_test/evaluation_summary.json`
- Operating-point table:
  `anatomy/evaluations/fracatlas_v7_yolo11s_test/operating_points.csv`
- Dataset provenance: `datasets/fracatlas_v7_yolo/provenance.json`
- Excluded-image report:
  `datasets/fracatlas_v7_yolo/excluded_images.csv`

The checkpoint SHA-256 used for held-out evaluation is
`d4e2d396be03d81aea1b90575501d3718f5d3160da0d9b117cdeaf1b80e84738`.
