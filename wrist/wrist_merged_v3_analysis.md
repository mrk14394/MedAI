# wrist_merged_v3 Training Analysis

> Historical document (superseded 2026-07-22). Its dataset-size, negative-rate,
> leakage, operating-point, and v4 planning statements are not current. Use
> `wrist/CURRENT_STAGE.md`, `wrist/WRIST_PROGRESS_BOARD.md`, and the v6 audit/evaluation
> artifacts for current decisions. Retained only for model-lineage history.
**Generated:** 2026-06-10
**Model:** YOLO11s — wrist fracture detection
**Run directory:** `D:\MedAI_Workspace\MedAI\shared\runs\detect\wrist_merged_v3`

---

## Learning Curve Analysis

### Key Metrics at Best Epoch

| Metric | Value | Epoch |
|---|---|---|
| mAP50 (peak) | **0.8992** | 55 |
| mAP50-95 (peak) | **0.5000** | 60 |
| Precision | 0.8909 | @ epoch 55 |
| Recall | 0.8195 | @ epoch 55 |
| Train box loss | 1.3614 | @ epoch 55 |
| Val box loss | 1.4865 | @ epoch 55 |
| Val/Train box ratio | **1.092** | @ epoch 55 |

**Total epochs trained:** 90 (early stopping, patience=30, set at epoch 120)
**Effective plateau:** epoch ~55–60 (smoothed mAP50 peak = epoch 56)
**Early stopping trigger:** stall from ~epoch 60, fired at epoch 90

### Loss Behavior

- Val/Train box loss ratio of **1.09** indicates mild overfitting, not severe. The model generalizes adequately but is near capacity for this dataset size and architecture.
- Val classification loss shows steady monotonic decline throughout all 90 epochs (from 1.85 → 0.867), confirming the class distinction is well learned. The localization (box loss) is the binding constraint.
- Training box loss continues declining past epoch 55 (1.36 → 1.14 at epoch 90) while val box loss stagnates at ~1.49–1.51. This divergence is the signature of localization overfitting — the model memorizes training bbox positions but fails to transfer tight localization to val set.

### P-R Gap Analysis

- **P = 0.8909, R = 0.8195 → gap = +0.071**
- Precision significantly exceeds Recall. The model is **conservative**: it only fires detections when confident, missing lower-contrast or atypical fractures entirely.
- For a clinical screening task (wrist fracture detection), this bias is the **wrong direction** — missed fractures (FN) are the critical failure mode, not false alarms.
- Root cause candidates: (1) insufficient negative/background examples in training data (12 background images / ~2500 total = 0.5%), causing the model to over-learn "fire confidently or not at all"; (2) underrepresented fracture subtypes (greenstick, torus, nondisplaced hairline) that produce ambiguous features.

### mAP50 vs mAP50-95 Gap

- **mAP50 = 0.8992, mAP50-95 = 0.4994 → gap = 0.400**
- This is a **large localization gap**. The model correctly classifies fracture presence (high mAP50) but bounding box tightness degrades sharply at stricter IoU thresholds (0.55–0.95).
- At imgsz=640, thin cortical fracture lines subtend very few pixels. Small bbox regression errors produce large IoU degradation at higher thresholds.
- This is a direct argument for increasing imgsz to 768 or 960 in v4.

---

## vs Previous Model Comparison

| Metric | wrist_yolo11s_recall_img768 | wrist_merged_v3 | Delta |
|---|---|---|---|
| Precision | 0.876 | 0.8909 | +0.015 |
| Recall | 0.826 | 0.8195 | **-0.007** |
| mAP50 | 0.887 | 0.8992 | +0.012 |
| mAP50-95 | 0.450 | 0.4994 | **+0.049** |

### Interpretation

- mAP50-95 gain of **+0.049** is the most significant improvement — bbox localization quality improved substantially, likely due to the larger and cleaner merged dataset (3,876 training images vs smaller prior set).
- mAP50 improved by +0.012 — modest but consistent.
- Recall **regressed slightly (-0.007)**. This is not negligible for a screening tool. wrist_merged_v3 is more precise but slightly less sensitive than the previous recall-focused model.
- The previous model (`wrist_yolo11s_recall_img768`) was explicitly trained with recall focus at img768. The v3 run used img640 with default loss weights, explaining the precision-biased outcome.
- **Net verdict:** v3 is the better overall model (higher mAP50-95, higher mAP50) but the recall regression must be reversed in v4.

---

## Root Cause of Plateau (Epoch ~55–60)

### Primary Cause: Dataset Ceiling

The model reached the information ceiling of the current training distribution. Evidence:
1. Val cls loss continued declining (language/class signal not exhausted) but val box loss plateaued — the dataset does not contain enough annotation variety to improve localization further.
2. The plateau occurred at epoch 55 out of 120 configured epochs — only 46% through the schedule. This is characteristic of small dataset saturation, not LR schedule exhaustion.
3. The merged dataset has 3,876 training images with 3,983 instances — just over 1 instance per image on average. Thin fracture lines with ~1 annotation/image provide limited gradient signal for bbox head learning.

### Secondary Cause: imgsz=640 Resolution Limit

At 640px input, thin cortical fracture lines may span only 2–4 pixels after downsampling through YOLO's P3/P4/P5 feature pyramid. This creates an inherent localization ceiling that no amount of additional epochs can overcome.

### Tertiary Cause: Conservative Augmentation (No Mixup / Copy-Paste)

v3 used mixup=0.0 and copy_paste=0.0. Without synthetic fracture instance generation, the model sees each fracture pattern only in its original context. Rare fracture morphologies (greenstick, buckle, nondisplaced) that appear infrequently in the dataset do not receive sufficient augmented exposure.

### LR Schedule Note

v3 used `cos_lr=True` with `lr0=0.01, lrf=0.01`. At epoch 55, the cosine schedule had reduced LR to approximately 0.015 (mid-decay). The final LR at epoch 90 was ~0.005. The plateau precedes any LR exhaustion, confirming the bottleneck is data, not optimization.

---

## Fine-Tune Plan for v4

Full configuration: `D:\MedAI_Workspace\MedAI\wrist\finetune_v4_plan.yaml`

### Summary of Key Changes

| Parameter | v3 | v4 | Rationale |
|---|---|---|---|
| Base weights | yolo11s.pt (ImageNet) | wrist_merged_v3 best.pt | Fine-tune from learned fracture features |
| imgsz | 640 | 768 | Recover thin-line localization, address mAP gap |
| epochs | 120 (stopped 90) | 60 | Fine-tuning converges faster |
| patience | 30 | 20 | Tighter early stopping |
| lr0 | 0.01 | 0.001 | Fine-tune LR (10x lower) |
| box loss weight | 7.5 | 9.0 | Penalize bbox regression harder → tighter boxes |
| cls loss weight | 0.5 | 0.3 | Reduce precision bias, improve recall |
| mixup | 0.0 | 0.1 | Synthetic fracture exposure |
| copy_paste | 0.0 | 0.1 | Fracture instance augmentation |
| multi_scale | 0.0 | 0.5 | Multi-resolution robustness |
| degrees | 10 | 15 | Oblique fracture coverage |
| scale | 0.3 | 0.5 | Harder scale variation |
| erasing | 0.0 | 0.3 | Simulate cast/splint occlusion |

### Dataset Cleaning (Required Before v4)

1. **Add normal background images:** Minimum 300 empty-label normal wrist X-rays. The current 0.5% background rate (12/2500 images) is the most likely cause of the precision/recall imbalance. Source: MURA (Stanford), RSNA Bone Age dataset.
2. **Audit false negatives:** Review FN images from `runs/detect/wrist_yolo11s_recall_img768_clinical_review/false_negative_review_conf_0p005/`. Identify and re-annotate any missed fractures.
3. **Tighten bbox annotations:** Loose bbox annotations on fracture lines directly suppress mAP50-95. Verify boxes are tight to the fracture, not to the whole bone segment.
4. **Remove duplicates:** Check for image overlap between train/val splits. Any leakage inflates validation metrics.

### Expected v4 Targets

| Metric | v3 actual | v4 target |
|---|---|---|
| mAP50 | 0.8992 | ≥ 0.905 |
| mAP50-95 | 0.4994 | ≥ 0.530 |
| Recall | 0.8195 | ≥ 0.850 |
| Precision | 0.8909 | ≥ 0.875 (minor acceptable drop) |
| FNR @ conf=0.25 | ~14.4% | < 10% |

---

## Clinical Operating Point Recommendation

Based on the confidence threshold analysis from WRIST_MODEL_NOTES.md (measured on `wrist_yolo11s_recall_img768`, applicable as directional guidance for v3):

| Use Case | conf | Precision | Recall | FNR | FN | FP | Rationale |
|---|---|---|---|---|---|---|---|
| **Maximum sensitivity (ED screening)** | 0.005 | 0.219 | 0.964 | 3.61% | 11 | 1046 | Minimizes missed fractures; all positives reviewed by clinician |
| **High sensitivity (outpatient)** | 0.01 | 0.296 | 0.948 | 5.25% | 16 | 687 | Practical balance for radiologist triage support |
| **Balanced (second read)** | 0.10 | 0.654 | 0.898 | 10.2% | 31 | 145 | Usable as second-read assist with manageable FP load |
| **Precision-priority (alert only)** | 0.25 | 0.801 | 0.856 | 14.4% | 44 | 65 | Low alarm fatigue; only high-confidence detections surfaced |

**Recommended operating point for this system: conf=0.01**

Rationale: In wrist fracture screening, a missed fracture (FN) results in delayed treatment, pain, potential malunion, and liability. FP at conf=0.01 produces 687 false alarms per batch but all are reviewed by a clinician before acting. The asymmetry of consequences (FN >> FP) justifies the sensitivity-priority operating point.

**Critical limitation:** The specificity (FP rate on normal wrists) is not validated. The test set contains 0 background images. Before any clinical use, validate on a held-out set with ≥200 confirmed-normal wrist X-rays to measure specificity and false-positive-per-image rate. This is the single most important missing validation.

---

## Deploy Checklist

### Pre-Deploy Validation
- [ ] Verify best.pt path resolves: `D:\MedAI_Workspace\MedAI\shared\runs\detect\wrist_merged_v3\weights\best.pt`
- [ ] MODEL_REGISTRY.json updated and `wrist_detection_primary` points to `wrist_merged_v3`
- [ ] Run inference on 5 held-out test images, confirm output format
- [ ] Confirm imgsz=640 in inference config matches training imgsz
- [ ] Verify conf threshold set to 0.01 (screening mode) in pipeline config

### Integration Checks
- [ ] Update any hard-coded model path references in wrist inference scripts
- [ ] Confirm wrist pipeline loads from MODEL_REGISTRY (not hard-coded path)
- [ ] Smoke test: single image → detection → bbox overlay → report output
- [ ] Check GPU memory usage at imgsz=640, batch=1 for inference

### Validation Gates (Before Production)
- [ ] Run full val split: confirm mAP50 ≥ 0.895 (regression test vs v3 reported)
- [ ] Test on minimum 50 external images not in training set
- [ ] Validate on ≥50 confirmed-normal wrist X-rays (specificity gate — currently unvalidated)
- [ ] Clinical review: ≥2 fracture types represented in test set (displaced, nondisplaced)

### Documentation
- [ ] Update WRIST_MODEL_NOTES.md with v3 operating point table
- [ ] Record wrist_merged_v3 as new baseline in model history
- [ ] Note: MODEL_REGISTRY reserve entry `wrist_yolo11s_recall_img768` retained as fallback

### Rollback Plan
- Registry fallback: set `wrist_detection_primary` back to `wrist_yolo11s_recall_img768`
- Weights available at: `runs/detect/runs/detect/wrist_yolo11s_recall_img768/weights/best.pt`
- Previous baseline metrics: P=0.876, R=0.826, mAP50=0.887, mAP50-95=0.450
