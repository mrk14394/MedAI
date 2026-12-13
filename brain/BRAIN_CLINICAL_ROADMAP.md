# Brain Clinical Roadmap

## Current Principle

The brain folder is now the main path for MedAI brain work.
The current strategy is detector-first, not classifier-first.

## Near-Term Goal

Improve real-case localization quality so the system helps clinicians more reliably:
- increase useful detection accuracy
- improve precision without losing too much recall
- reduce false negatives carefully
- keep review-needed behavior safe

## Prototype Quality Targets

These are prototype targets, not clinical certification claims:
- recall / sensitivity: as high as possible, ideally above 0.90 on internal validation
- precision: ideally above 0.85 on internal validation
- specificity: track and improve alongside precision
- false negative rate: minimize aggressively

## Priority Order

1. Localization first
2. Real-case tuning second
3. Classification as stage 2 later
4. More advanced explainability only after detector behavior is stable

## What Changed In The Current Tuning

The current config is tuned toward a safer clinical detector path:
- lower model-side candidate threshold to preserve sensitivity
- moderate postprocess threshold to control junk boxes
- stronger single-lesion prior driven by config instead of hardcoded values
- slightly softer edge suppression to reduce missed lesions near the skull margin

## Practical Workflow

1. Run the upgraded brain assistant on real MRI cases.
2. Separate outcomes into:
   - correct localization
   - miss / false negative
   - hallucinated box / false positive
3. Tune confidence, domain guard, and anatomical guard using those real cases.
4. Only after localization is stable, add classification support.

## Why Classification Is Not First

A classifier can help subtype a lesion, but it cannot repair a detector that points to the wrong place or misses the lesion.
Because of that, localization remains the main bottleneck and the main roadmap priority.

## Next Recommended Work

1. Build a small real-case validation pack from your own images.
2. Track precision, recall, specificity, FNR, ROC-AUC, and PR-AUC from that pack.
3. Tighten the workflow around review-needed rules.
4. Start a classifier branch only after detector behavior is acceptable on real cases.
