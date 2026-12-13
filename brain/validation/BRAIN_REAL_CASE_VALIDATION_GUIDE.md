# Brain Real-Case Validation Guide

## Purpose

This folder is for the next roadmap step:
- validate the brain detector on real cases
- track clinical-style metrics
- tune thresholds using real behavior, not only training metrics

## Why This Matters

The current detector is already strong on its own validation set.
The next important step is checking how it behaves on your real MRI cases.

This is the step that helps us move toward a more clinically useful prototype.

## Folder Contents

- `brain_real_case_template.csv`
  Main ground-truth template for real-case validation.
- `BRAIN_REAL_CASE_VALIDATION_GUIDE.md`
  This guide.

## Ground Truth Template Columns

Main required columns:
- `Filename`
- `Has Tumor GT`

Optional helper columns:
- `Expected Primary Class`
- `Notes`
- `Reviewed By`
- `Case Group`

## How To Use

### Step 1
Put the MRI cases you want to test into:
- `brain\inputs\brain_images`

### Step 2
Generate or refresh the CSV template:
- `python brain\scripts\build_brain_validation_template.py`

### Step 3
Open:
- `brain\validation\brain_real_case_template.csv`

Then fill at least:
- `Has Tumor GT`

Use:
- `1` for tumor present
- `0` for tumor absent

### Step 4
Run validation:
- `brain\run_brain_validation.ps1`

This will run the upgraded detector with the ground truth file attached.

### Step 5
Open the newest validation output and check:
- report spreadsheet
- metrics JSON
- review-needed behavior
- false negative cases
- false positive cases

## What To Look At First

Priority metrics:
- recall / sensitivity
- precision
- specificity
- false negative rate
- false positive rate
- ROC-AUC
- PR-AUC

In this workflow, reducing false negatives remains the highest priority.
But we still want to keep review burden reasonable.

## Practical Tuning Loop

1. Run validation on the real-case pack.
2. Check false negatives first.
3. Check whether the detector is missing real lesions because thresholds or guards are too strict.
4. Then check false positives and noisy review load.
5. Tune carefully and repeat.

## Main Rule

Do not tune only for prettier metrics.
Tune for safer and more useful clinical review behavior.
