# Brain Classification Conflict Handling

This note defines how the combined Brain_Baseline-5 assistant should present detector/classifier disagreement.

## Why this exists

The detector is now much stronger after dataset cleanup. That means some remaining weak behavior is no longer pure localization error. A common failure pattern is:

- detector finds a plausible suspicious region
- stage-2 classifier predicts `notumor` or produces weak subtype confidence

If we show that output naively, the interface can look more certain than it should.

## Working rules

### 1. Detector positive + classifier `notumor`

Treat as:

- `Classification conflict`
- reason: `detector_positive_vs_notumor`
- review emphasis: strong

This should not be shown as a normal subtype support label.

### 2. Detector positive + classifier blank

Treat as:

- `Subtype uncertain`
- reason: `classifier_blank`

### 3. Detector positive + classifier confidence below 55%

Treat as:

- `Subtype uncertain (<predicted class>)`
- reason: `classifier_low_confidence`

### 4. Detector positive + classifier confidence 55% or above on non-`notumor`

Treat as:

- subtype support
- usable as soft context, not final diagnosis

## UX wording

Use:

- `Subtype support: Meningioma`
- `Subtype support: Pituitary`
- `Subtype support: Glioma`
- `Subtype support: Classification conflict`
- `Subtype support: Subtype uncertain`

Avoid:

- `confirmed tumor`
- `diagnosis complete`
- `classifier proved no tumor`

## Dataset implication

Conflict cases should be saved for classifier retraining. They are especially useful for:

- hard negatives
- detector-positive / classifier-`notumor` disagreements
- low-confidence subtype crops
- anatomically confusing bright regions

## Next use

The crop builder based on Brain_Baseline-5 should create folders for:

- detector-positive classifier support
- detector-positive classifier conflict
- detector-positive classifier uncertain

Those folders can be reviewed and reused to build a stronger crop-level stage-2 classifier.
