# Ready To Run Wrist Upgrade

## What is already enabled

The wrist pipeline is now wired to the MedAI extension layer with safe defaults.

Current active defaults in [configs/medai_features.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/configs/medai_features.json):
- `soft_nms = true`
- `confidence_threshold = 0.15`
- `soft_nms_score_threshold = 0.05`
- `max_detections = 10`
- `debug = true`

These defaults are meant to:
- reduce overlapping duplicate boxes
- suppress very weak false positives
- keep borderline fracture candidates instead of deleting them too aggressively
- make logs easier to read during tuning

## Expected log example

You should now see lines like:

```text
[INFO] postprocess=soft_nms | confidence_threshold=0.150 | boxes=8->3
```

This means:
- 8 raw candidate boxes entered post-processing
- 3 boxes remained after filtering and Soft-NMS

## How to switch methods

### Hard NMS

```json
"features": {
  "hard_nms": true,
  "soft_nms": false,
  "weighted_box_fusion": false
}
```

### Soft-NMS

```json
"features": {
  "hard_nms": false,
  "soft_nms": true,
  "weighted_box_fusion": false
}
```

### Weighted Box Fusion

```json
"features": {
  "hard_nms": false,
  "soft_nms": false,
  "weighted_box_fusion": true
}
```

## Recommended starting point

For wrist fracture detection, start with:
- `soft_nms = true`
- `confidence_threshold = 0.15`
- `iou_threshold = 0.30`
- `soft_nms_sigma = 0.50`
- `soft_nms_score_threshold = 0.05`
- `max_detections = 10`

## When to tune further

### Too many false positives
- increase `confidence_threshold` to `0.20` or `0.25`
- reduce `max_detections`

### Missing subtle fractures
- lower `confidence_threshold` to `0.10`
- keep `soft_nms` instead of `hard_nms`

### Too many overlapping boxes remain
- lower `iou_threshold` slightly to `0.25`

## Backward compatibility

If you want legacy behavior back immediately:

```json
"features": {
  "hard_nms": false,
  "soft_nms": false,
  "weighted_box_fusion": false
}
```

That disables post-processing enhancement without removing the integration code.
