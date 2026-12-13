# Medical 5 Review Tuning

## Purpose
This file records the current review and confidence tuning for the Medical 5 assistant.
The goal is to reduce false negatives first, while keeping false positives manageable for clinician review.

## Current Default Tuning
- `postprocess.confidence_threshold = 0.10`
- `postprocess.iou_threshold = 0.25`
- `postprocess.soft_nms_score_threshold = 0.03`
- `postprocess.max_detections = 8`
- `review_rules.low_confidence_threshold = 70.0`
- `review_rules.multiple_finding_threshold = 2`

## Why These Values
- Lower `confidence_threshold` keeps borderline findings alive so the model misses fewer lesions.
- Lower `soft_nms_score_threshold` preserves weak but potentially relevant boxes for human review.
- Slightly lower `iou_threshold` helps suppress duplicate clutter earlier.
- Lower `max_detections` keeps the report readable on noisy images.
- Higher `low_confidence_threshold` marks more uncertain findings as review-needed.
- Lower `multiple_finding_threshold` flags noisy multi-box cases earlier, which is often safer clinically.

## Practical Tuning Direction
If false negatives still feel too high:
- lower `confidence_threshold` to `0.08`
- lower `soft_nms_score_threshold` to `0.02`
- keep `review_on_unstable_attention = true`

If false positives become too tiring for clinicians:
- raise `confidence_threshold` to `0.12` or `0.15`
- raise `multiple_finding_threshold` to `3`
- keep review on unstable attention enabled

## Clinical Framing
This system reports AI-assisted findings only.
Human clinical review remains required for all flagged studies.
