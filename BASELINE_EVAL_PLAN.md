# Baseline Evaluation Plan

## Purpose
This plan defines what must be checked before moving from `01_QUICK_START_BASELINES` to `02_SERIOUS_TRAINING`.

The goal is not to chase impressive numbers too early.
The goal is to verify that the baseline path is:
- trainable
- inspectable
- readable
- stable enough for review

## Targets
- brain baseline
- wrist baseline
- medical5 reference baseline

## Evaluation Order
1. Brain baseline
2. Wrist baseline
3. Medical5 reference check

## Core Questions
### Brain
- Does training complete successfully?
- Does inference run without crashing?
- Do suspicious-region boxes look plausible often enough to justify review?
- Are outputs readable enough for later clinician review?
- Are false positives obviously dominating the output?

### Wrist
- Does the model produce duplicate or cluttered boxes?
- Are confidence scores grouped in a readable way?
- Are high-confidence boxes usually visually plausible?
- Does the output help organize review rather than create confusion?

### Medical5
- Does this dataset behave as a useful stress-check only?
- Does it reveal instability, weak class behavior, or odd labeling?
- Does it support learning, or does it mostly create noise?

## Minimum Metrics to Track
### Detection Metrics
- precision
- recall
- F1-score
- mAP50

### Review-Support Metrics
- output readability
- confidence grouping quality
- review-needed usefulness
- false-positive burden
- obvious off-target box rate

## What Counts as Baseline Success
A baseline is successful when:
- training finishes reliably
- inference works reliably
- output folders are created correctly
- example outputs are understandable
- false positives are not completely overwhelming
- at least a small subset of cases looks review-worthy

## What Counts as Failure
A baseline should be held back if:
- training crashes repeatedly
- outputs are too noisy to read
- boxes are obviously off-target most of the time
- confidence scores are misleading
- review materials become harder to use, not easier

## Practical Run Sequence
### 1. Brain dry run
Use the quick-start runner and check resolved settings first.

### 2. Brain baseline training
Run the safe baseline path first, preferably stability-first settings.

### 3. Brain output review
Inspect a small sample manually.
Sort into:
- clean
- usable with caution
- noisy / wrong

### 4. Wrist baseline training
Repeat the same process.

### 5. Medical5 reference check
Use it as a stress-check, not as the main truth source.

## Documentation to Produce After Each Run
- run name
- dataset used
- settings used
- whether training completed
- whether inference completed
- top visible strengths
- top visible failures
- whether the dataset stays in baseline tier or gets deferred

## Decision Rule
Do not move up to `02_SERIOUS_TRAINING` just because a model runs.
Move up only when the baseline path produces outputs that are stable enough to learn from and safe enough to review.
