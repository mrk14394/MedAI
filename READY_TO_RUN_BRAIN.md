# Ready To Run Brain Upgrade

## What is already enabled

The brain tumor detection pipeline now uses the same optional MedAI post-processing hook pattern as the wrist pipeline.

Current defaults from [configs/medai_features.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/configs/medai_features.json):
- `soft_nms = true`
- `confidence_threshold = 0.15`
- `soft_nms_score_threshold = 0.05`
- `max_detections = 10`
- `debug = true`

## What you should see in logs

```text
[INFO] postprocess=soft_nms | confidence_threshold=0.150 | boxes=6->2
```

This means the raw detector candidates were reduced before visualization and reporting.

## Metrics now included

If you provide ground truth, the pipeline will now report:
- precision
- recall
- false negative rate
- F1-score

Required ground truth columns:
- `Filename`
- `Has Tumor GT`

## Rollback

To return to legacy-like behavior without removing the hook:

```json
"features": {
  "hard_nms": false,
  "soft_nms": false,
  "weighted_box_fusion": false
}
```
