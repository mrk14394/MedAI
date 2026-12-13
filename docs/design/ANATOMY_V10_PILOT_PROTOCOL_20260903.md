# Anatomy v10 — paired development pilot

## Purpose

Test whether source-balanced fine-tuning improves the weakest validation group
relative to matched natural-source fine-tuning. This is an exploratory development
experiment, not an independent test, prospective preregistration, clinical gate,
or state-of-the-art claim. The design follows already-observed v9 test failures.

The v9 model, source data, labels, clinical model registry, and v9 evaluation are
not modified. No old or new test cohort is opened by this pilot. No automatic
promotion, long-run expansion, driver change, or external data upload occurs.

## Fixed design, before inspecting pilot results

- Base: v9's completed 100-epoch YOLO11s checkpoint, SHA256
  `78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b`.
- Two separate arms start from that same checkpoint, not from each other:
  natural source proportions and exactly 50:50 FracAtlas/GRAZ sampled exposures.
- Each arm: **3 sampled epochs, 4,096 image draws per epoch**, batch 4, 768 px,
  one GPU, workers 0, seed 14394, AdamW, starting LR 0.0001. A sampled epoch is
  NOT a full pass through 16,482 training images. Oversampling does not create
  new independent patients or data.
- Same augmentations and optimizer settings across arms; mosaic/mixup are off
  so additional mosaic images cannot defeat the source-exposure accounting.
- Natural sampling draws shuffled original training indices; balanced sampling
  draws 2,048 indices per source each epoch, cycling shuffled pools if necessary.
  Both planned and actually consumed source counts are saved and checked.
- Every checkpoint is evaluated on all 603 FracAtlas and 2,950 GRAZ validation
  images, with the same disk/OpenCV decoder and bounded prediction batches.
- Actual source image hashes are checked against the upstream manifest; label
  hashes and membership are frozen in a run-local development index. Patient
  and exact-content audits are inherited and checked. FracAtlas lacks patient
  identifiers, so patient isolation still cannot be proven for that source.

## Selection, with no dataset-name routing

One **global** threshold applies to both sources. Source IDs are for sampling and
evaluation stratification, never an inference-time oracle. Grid:
0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50.

| Criterion | FracAtlas | GRAZ |
|---|---:|---:|
| Detection recall | >= 0.30 | >= 0.74 |
| Detection mAP50-95 | >= 0.1231 | >= 0.44 |
| Image sensitivity | >= 0.72 | >= 0.91 |
| Image specificity | >= 0.90 | >= 0.90 |

At each threshold, calculate all eight `metric / required_minimum` ratios.
Maximize the smallest ratio; tie-break by macro image balanced accuracy, then
higher threshold. Select checkpoints by the same lexicographic rule, keeping
the earlier epoch on exact ties. This explicitly prioritizes the weakest criterion
instead of pooled mAP. A score below 1 is not a pass. Even all eight validation
point estimates passing is not independent confirmation or clinical approval.

The comparison includes v9 re-evaluated using this same development protocol.
Native trainer `best.pt`/`last.pt` are training recovery artifacts; the authoritative
selection is `selection.json` plus the byte-identical `checkpoints/selected.pt`
copied from an explicitly evaluated epoch snapshot.

## Smoke and operational safety

Run the complete workflow first with `-Smoke`: one 32-draw epoch per arm,
16 positive and 16 negative validation images per source. Its outputs are
engineering-only, never eligible operating-point or quality evidence. The smoke
does not rehash all source images; the real pilot does.

Require AC power, sufficient free RAM, and single-GPU fixed batches. Stop on a
technical failure or a changed batch size; do not silently retry, reinterpret
partial results as a quality decision, or change the frozen protocol. Checkpoints
are retained after each complete epoch. This first pilot does not implement an
automatic mid-epoch resume; native artifacts remain available for an audited
recovery. The prior Windows 0x116 crash remains a separate unresolved incident.

## Outputs and human review

Run family: `shared/runs/anatomy/fracture_detection/anatomy_v10_balanced_pilot/`.
Each fresh experiment has `config`, `provenance`, `logs`, `metrics`, `figures`,
`baseline`, and separate `arms/natural` and `arms/balanced` directories. The final
`PILOT_REPORT.md` and `metrics/comparison.json` summarize the paired results.
Stage logs, per-epoch group graphs, frozen image lists, predictions, and hashes
are retained locally. Do not publish image/prediction-level artifacts to Git.

Each validation evaluation generates a bounded diagnostic review queue for
false-negative/false-positive images. Labels are not automatically corrected.
These validation cases remain validation cases and are **not eligible for training**.
Training-only hard-negative mining and clinician-approved label adjudication
remain follow-up work, not something this source-balancing experiment pretends
to have completed. External evaluation requires new independently held-out cases.

## References

- [FracAtlas source dataset](https://doi.org/10.6084/m9.figshare.22363012).
- [GRAZPEDWRI-DX source dataset](https://doi.org/10.6084/m9.figshare.14825193).
- [Ultralytics custom trainer/loader integration](https://docs.ultralytics.com/usage/engine/).
  Implementation is tested against local Ultralytics 8.4.43; no package upgrade.
- [Scikit-learn threshold selection and held-out calibration](https://scikit-learn.org/stable/modules/classification_threshold.html).
