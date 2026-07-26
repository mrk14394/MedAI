# MedAI Project Roadmap

## Purpose
MedAI is the clinician-facing imaging review and visibility support track inside the MedAI+CHIRON ecosystem.

It is designed to support:
- reviewability
- visibility
- explainability
- clinician awareness
- structured review preparation

It is not intended to act as an autonomous diagnosis system.

## Current Position
MedAI currently operates as an AI-assisted review prototype.
The strongest active branch is the brain imaging review workflow, with clinician-facing review materials already prepared.

## Development Stages
### Stage 1: Local Foundation
- local training and inference setup
- output saving and run history
- basic reporting and visualization
- CPU-friendly workflow improvements

### Stage 2: Test Validation and Localization Hardening
- reduce obviously wrong boxes
- improve thresholding and stability
- separate cleaner outputs from weak outputs
- build test checks and failure buckets

### Stage 3: Clinical Review Preparation
- create clinician-facing review packs
- create case summaries, forms, and safe wording
- prepare review-needed logic
- prepare sample cases for feedback

### Stage 4: Expert Feedback Integration
- collect clinician plausibility feedback
- import expert-reviewed responses
- tune confidence thresholds and review rules
- analyze false positives and false negatives
- refine explainability presentation

### Stage 5: Controlled Clinical Support Readiness
- improve auditability and traceability
- strengthen safe failure behavior
- document intended use and limits clearly
- validate usefulness inside real review workflow
- expand with DICOM, calibration, and uncertainty support where practical

## Active Workstreams
### Brain Imaging
- suspicious-region localization
- heatmap support
- clinician review pack workflow
- future segmentation branch using stronger datasets

### Musculoskeletal / Fracture
- fracture localization and risk grouping
- future classifier and detection refinement
- future dataset expansion for cleaner negative and wrist-specific cases

### Shared MedAI Infrastructure
- reporting
- explainability
- review workflow wording
- dataset intake and validation

## What Contributors Can Help With
- dataset cleanup and audit
- clinician-safe visualization
- feedback import tooling
- false positive / false negative analysis
- workflow simplification
- documentation and safe deployment thinking

## Important Rule
All MedAI outputs must remain reviewable, traceable, overrideable, and uncertainty-aware.
