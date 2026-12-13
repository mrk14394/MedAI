# Brain Folder

## Purpose

This is the main MedAI folder for brain imaging work.

This folder should be treated as the newer and better path compared with tumor/.
It follows the current MedAI roadmap more closely:
- localization first
- classification second
- explainability and review support on top of the detector

## What To Use First

### Inference
Use:
- run_brain_assistant_upgraded.ps1
- scripts\\brain_local_assistant_upgraded.py

This is the current primary local assistant for brain detection.

### Training
Use:
- run_train_brain_detector_gpu.ps1
- scripts\\train_brain_detector.py

This is the current primary training path for brain localization.

## Why brain/ Is The Primary Path

Compared with tumor/, this folder is intended to be:
- cleaner for future maintenance
- more aligned with the current roadmap
- focused on correct localization before subtype classification
- easier to tune for review-needed behavior and clinical safety

## Current Priority

1. Localization first using brain_local_assistant_upgraded.py
2. Classification second using brain_multiclass_local_assistant.py
3. Optional explainability after detection quality is stable

## Recommended Workflow

1. Train or update the detector in this folder.
2. Validate localization quality first.
3. Tune confidence, anatomical guard, and review-needed rules.
4. Add classification only after the detector is behaving well.

## Legacy Compatibility

- The old tumor/ folder is still kept for backward compatibility.
- Do not delete it unless you are sure nothing depends on it.
- New development should prefer brain/.
