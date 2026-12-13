# Brain Progress Roadmap

## Purpose

This note keeps the brain roadmap easy to read while the project grows.
The main rule is still:
- localization first
- classification second
- explainability in support of clinically useful review

## Current Status

### 1. Brain Detection / Localization
Status: active main path

What is already done:
- brain/ is now the primary path for brain work
- a new YOLO localization dataset has been prepared and cleaned
- the detector was trained successfully and reached strong validation metrics
- the upgraded brain assistant is already using the new detector weights
- review-needed, anatomical guard, and domain guard are active

Current priority:
- improve real-case localization quality
- reduce false negatives without bringing back noisy false positives
- keep the workflow safe for human review

### 2. Brain Classification
Status: ready as stage 2 branch

What is being added now:
- a dedicated brain MRI classifier branch under brain/
- a clean training script for classification
- a local inference script for classification
- a configuration file and runner scripts

Role of this branch:
- not the main workflow yet
- should support the detector later
- should help with subtype support and explainability after localization is stable

### 3. Grad-CAM / Explainability
Status: available as optional classifier-side explainability

Current plan:
- keep detector non-gradcam explainability available
- add classifier Grad-CAM in a cleaner and more trustworthy way
- prefer classifier Grad-CAM over forcing detector Grad-CAM everywhere

Implementation note:
- if jacobgil/pytorch-grad-cam is available, use it
- otherwise use a built-in native Grad-CAM fallback for CNN classifiers

## Main Roadmap

### Phase A: Detector-first clinical tuning
1. Validate the detector on real MRI cases.
2. Tune confidence, soft-NMS, and review-needed behavior.
3. Track recall, precision, specificity, and false negative rate.
4. Keep the detector as the primary brain workflow.

### Phase B: Classification support
1. Train a classifier on the 4-class brain MRI dataset.
2. Use it first as a standalone experimental branch.
3. Later connect it as stage 2 after localization.
4. Use Grad-CAM here because it is easier to interpret on classifier outputs.

### Phase C: Detector + classifier fusion
1. Detect lesion region.
2. Crop region or whole-brain context.
3. Classify subtype support.
4. Present AI-assisted finding with clinician review recommendation.

## What To Use Right Now

### Main detector path
- brain\run_brain_assistant_upgraded.ps1
- brain\scripts\brain_local_assistant_upgraded.py

### Classification experimental path
- brain\run_train_brain_classifier.ps1
- brain\run_brain_classifier.ps1
- brain\scripts\train_brain_classifier.py
- brain\scripts\brain_classifier_local.py

## Short Guidance

If the question is "what should I trust more today?"
- trust the detector path more than the classifier path
- use classification as an add-on, not the core decision path yet
