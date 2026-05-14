# Ready To Run Calibration

## What this adds

MedAI now supports optional post-hoc confidence calibration for both:
- wrist fracture detection
- brain tumor detection

Current supported methods:
- `temperature_scaling`
- `platt_scaling`
- `identity`

## Current default

In [configs/medai_features.json](/C:/Users/USER/Documents/Codex/2026-04-23-ai-core-logic-risk-bounding-box/configs/medai_features.json), calibration is currently disabled:

```json
"calibration": false
```

This keeps current behavior stable until you explicitly enable it.

## How to enable

### Temperature scaling

```json
"features": {
  "calibration": true
},
"calibration": {
  "method": "temperature_scaling",
  "temperature": 1.5
}
```

### Platt scaling

```json
"features": {
  "calibration": true
},
"calibration": {
  "method": "platt_scaling",
  "alpha": 1.0,
  "beta": 0.0
}
```

## Expected log example

```text
[INFO] calibration=temperature_scaling | boxes=3 | mean=0.642->0.581 | max=0.910->0.842
```

This means:
- 3 box confidences were calibrated
- the average score became more conservative
- the top score was reduced after calibration

## Why this is useful

Raw detector confidence often looks stronger than it should.
Calibration helps make thresholding and risk triage more trustworthy, especially when the model is used for review support.

## Rollback

Set:

```json
"features": {
  "calibration": false
}
```

No retraining is required for rollback.
