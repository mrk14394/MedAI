# MedAI Project Roadmap

Updated: 2026-09-02

## Year-3 deadline priority

The immediate program target is a controlled hospital shadow-mode pilot before
the end of Year 3. The critical path is a narrowly scoped, clinician-only
wrist-fracture second-reader/triage aid. It is not an authorization for routine
diagnosis or autonomous use.

The dated milestones, parallel agent ownership, release gates, external
dependencies, and regulatory/QMS path are defined in
[`docs/design/YEAR3_CONTROLLED_PILOT_ROADMAP.md`](docs/design/YEAR3_CONTROLLED_PILOT_ROADMAP.md).
That document is the coordination source of truth for work contributing to the
Year-3 pilot.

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

The platform is at Stage 3.5 tooling readiness. No current model has sufficient
clinical evidence or authorization for clinical decision-making. The Year-3
roadmap therefore targets approved shadow mode first, with retrospective
external evaluation and institutional approvals as hard prerequisites.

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
