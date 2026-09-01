# Anatomy v9 governed training

Updated: 2026-09-01

## Scope

Anatomy v9 upgrades two complementary tasks without collapsing incompatible
labels:

1. **Fracture localization** — a one-class YOLO11s candidate using FracAtlas v7
   and GRAZPEDWRI-DX boxes.
2. **Musculoskeletal abnormality/anatomy classification** — a multi-task MURA
   v1.1 model using study-level normal/abnormal labels and seven body regions.

MURA abnormality labels are broader than fracture and provide no lesion box.
They are therefore not converted to detector positives or negatives.

## FracAtlas + GRAZ candidate

The builder consumes the existing audited datasets and creates hardlinks, not
copies. This keeps disk growth small and retains source provenance.

Verified v9 build:

| Source/split | Images |
|---|---:|
| FracAtlas train | 2,880 |
| FracAtlas validation | 603 |
| FracAtlas frozen test | 513 |
| GRAZ train | 13,602 |
| GRAZ validation | 2,950 |
| GRAZ frozen test | 3,775 |

- total source images audited: 24,323;
- training-tree images: 16,482 train + 3,553 validation;
- exact-content hashes crossing splits: 0;
- GRAZ patients: 6,091;
- GRAZ patients crossing splits: 0;
- frozen tests materialized into training tree: no.

Training uses YOLO11s, 768 px, batch 8, AdamW, AMP, deterministic seed 14394,
100 requested epochs, patience 25, and checkpoints every 10 epochs. Completion
triggers one evaluation on each frozen source test cohort. The evaluator writes
standard localization metrics and fixed threshold operating metrics, then marks
the result as either `eligible_for_clinician_review_not_auto_promotion` or
`reject_or_revise`. It never edits `MODEL_REGISTRY.json`.

```powershell
.\anatomy\run_train_anatomy_multisource_v9.ps1

# Resume after interruption
.\anatomy\run_train_anatomy_multisource_v9.ps1 -Resume
```

For a detached long run, `watch_and_evaluate_anatomy_v9.ps1` can wait on the
recorded training PID and opens the frozen cohorts only when the process exits
successfully, the run manifest says `completed`, and `checkpoints/best.pt`
exists.

## MURA v1.1 ZIP-streaming candidate

The MURA pipeline reads images directly from the 3.14 GiB ZIP. It performs a
SHA-256 check, ZIP path/encryption/collision checks, official CSV coverage and
label checks, and patient overlap checks before importing PyTorch or training.

The model shares an ImageNet-pretrained backbone and has two heads:

- binary abnormality, aggregated by mean view probability at study level; and
- seven-way region classification: elbow, finger, forearm, hand, humerus,
  shoulder, and wrist.

Default training uses DenseNet-169 at 320 px, batch 8, AdamW, AMP, a weighted
binary loss, region auxiliary loss, early stopping on study Cohen kappa, and a
fixed 0.5 validation threshold. Metrics include image/study ROC AUC, Cohen
kappa, sensitivity, specificity, F1, region accuracy, and per-region study
subgroups. The public archive contains no hidden challenge test, so validation
results are engineering evidence only.

```powershell
# Audit only; no terms acknowledgement or extraction required
.\anatomy\run_train_mura_v11.ps1 `
  -Archive C:\path\to\MURA.zip `
  -PreflightOnly

# Research training after the operator reviews the applicable Stanford terms
.\anatomy\run_train_mura_v11.ps1 `
  -Archive C:\path\to\MURA.zip `
  -AcknowledgeStanfordResearchTerms
```

The acknowledgement flag records an operator decision. It does not grant,
expand, or reinterpret license rights.

## Artifacts and reproducibility

Runs use:

`shared/runs/anatomy/<task>/<dataset>/<UTC>_<name>/`

Every run separates `config`, `provenance`, `metrics`, `figures`,
`checkpoints`, `logs`, `evaluation`, and recoverable trainer artifacts. Source
URLs and checksums are recorded in run manifests.

References:

- FracAtlas: https://doi.org/10.6084/m9.figshare.22363012
- GRAZPEDWRI-DX: https://doi.org/10.6084/m9.figshare.14825193
- MURA catalog: https://aimi.stanford.edu/datasets/mura-msk-xrays
- MURA dataset DOI: https://doi.org/10.71718/cwh3-0p32
- MURA paper: https://arxiv.org/abs/1712.06957
