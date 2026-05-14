# Wrist Fracture Local Model Notes

## Current Best Model

- Model: YOLO11s
- Weights: `runs/detect/runs/detect/wrist_yolo11s_recall_img768/weights/best.pt`
- Training data: `wrist_dataset/data.yaml`
- Training settings: 80 epochs, image size 768, batch 8, CUDA, random erasing disabled

## Test Metrics

Ultralytics test split, default validation behavior:

- Precision: 0.876
- Recall: 0.826
- mAP50: 0.887
- mAP50-95: 0.450

Custom IoU 0.50 operating point analysis:

| Threshold | Precision | Recall | False Negative Rate | FN Instances | FP Instances |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.25 | 0.8006 | 0.8557 | 0.1443 | 44 | 65 |
| 0.10 | 0.6539 | 0.8984 | 0.1016 | 31 | 145 |
| 0.05 | 0.5365 | 0.9148 | 0.0852 | 26 | 241 |
| 0.02 | 0.3843 | 0.9311 | 0.0689 | 21 | 455 |
| 0.01 | 0.2961 | 0.9475 | 0.0525 | 16 | 687 |
| 0.005 | 0.2194 | 0.9639 | 0.0361 | 11 | 1046 |

Full table: `runs/detect/wrist_yolo11s_recall_img768_clinical_review/operating_points.csv`

False-negative review images:

`runs/detect/wrist_yolo11s_recall_img768_clinical_review/false_negative_review_conf_0p005`

## Important Limitation

The dataset contains only 12 empty-label/background images out of 2500 files. The test split has 0 background images. This means specificity and normal-case false positive rate are not clinically validated yet.

For a screening-style setting, `conf=0.01` or `conf=0.005` can reduce missed fracture instances, but it will produce many false positives and must be reviewed by a clinician.

## Recommended Next Step

Collect a separate external validation set with many normal wrist X-rays and radiologist-reviewed fracture labels. Do not train on it. Use it only to measure sensitivity, specificity, false positives per image, and subgroup performance.
