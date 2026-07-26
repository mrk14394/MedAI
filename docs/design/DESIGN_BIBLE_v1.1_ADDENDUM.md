# MedAI + CHIRON Design Bible v1.1 addendum

Status: engineering baseline, not regulatory clearance
Date: 2026-07-27

## What changed

The v1.0 architecture is retained. Four enforceable controls are added:

- every normative requirement has an ID, owner, verification method, and evidence;
- current implementation is separated from target architecture and claims;
- model acceptance is defined before evaluation and includes safety/error slices;
- operations cover access, privacy, incidents, drift, rollback, and change approval.

## Binding product boundary

MedAI may detect, classify, localize, visualize, quantify uncertainty, and package
evidence for review within a documented intended use. CHIRON may organize
checklists, handovers, exceptions, and audit evidence. Neither system may:

- make a final diagnosis or exclude disease;
- prescribe, calculate a dose, or create/modify a clinician order;
- autonomously administer care or dismiss an escalation;
- present a heatmap as causal proof;
- claim clinical performance from training/validation metrics alone.

## Release gates

A component is releasable only when all applicable gates pass:

1. provenance/license and patient-group split integrity;
2. locked intended use and label semantics;
3. predefined acceptance metrics and clinically relevant error slices;
4. calibration, abstention/input guard, and failure-mode review;
5. readable outputs with explicit uncertainty and review status;
6. security/privacy/PHI checks and role-based authorization design;
7. traceability from requirement to test evidence;
8. model/data/version lineage and deterministic rollback;
9. clinician review on representative cases;
10. unresolved critical hazards equal zero.

An aggregate score cannot compensate for a failed hard gate.

## Visual review standard

Brain and musculoskeletal modules should use the same four-part visual grammar:
original image, detections/localization, bounded non-GradCAM evidence, and
model-attention view when technically valid. Panels must preserve orientation and
contrast, identify the heatmap method, show confidence as model output rather
than certainty, and state when a map is unavailable or fails quality checks.

## CHIRON workflow standard

Local workflow interviews are requirements inputs, not clinical policy. A
template remains draft until nursing, medical, pharmacy, quality, privacy, and IT
owners approve it. Patient-specific plans and verified orders always take
precedence. Medication-related tasks use hard stops and require human evidence.

## Anatomy expansion standard

New body parts are separate clinical products until proven otherwise. Shared
components are permitted; shared claims are not. Each anatomy gets its own
dataset card, model card, class ontology, external validation plan, clinician
review, calibration, input guard, and rollback entry.
