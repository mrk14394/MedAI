# MedAI + CHIRON Design Bible v1.0

**Medical Imaging Intelligence and Clinical Harness**
**First practical edition — Research-ready clinical support**
**26 July 2026**

> **Research-use-only.** This document describes a research and clinical-review support platform. It is not a diagnostic device specification, a treatment protocol, or evidence of clinical effectiveness. All AI-generated findings require qualified human review within an approved workflow.

---

## Document control

| Field | Value |
|---|---|
| Document owner | MedAI + CHIRON project team |
| Version | 1.0 |
| Status | Working design baseline |
| Intended readers | Clinical collaborators, imaging researchers, ML engineers, software engineers, data stewards |
| Primary scope | Wrist X-ray research workflow; model-agnostic shared platform architecture |
| Out of scope | Autonomous diagnosis, treatment recommendation, production hospital deployment |
| Review cadence | At every locked model, dataset, workflow, or policy change |

## How to use this document

This is a decision-making document, not a marketing brochure. It should be used to: (1) agree what the system is and is not permitted to do; (2) plan engineering increments; (3) prepare clinician-review studies; and (4) preserve traceability while models and interfaces change. Requirements stated with **must** are safety or traceability requirements for the research prototype. Requirements stated with **should** are strongly recommended design choices.

---

# 1. Executive vision

## 1.1 The problem

Medical-image AI is often presented as an isolated model that produces a label, a confidence score, and a coloured overlay. That is insufficient for a clinical environment. An image can be technically unsuitable, a view can be mislabeled, models can disagree, and a visually persuasive explanation can be unstable. Even a technically good model does not automatically enter a safe human workflow.

MedAI + CHIRON is designed to address that gap. The platform converts image-model output into **structured, inspectable evidence** and routes it through a clinician-supervised review workflow. It retains what happened, which model and data version were involved, what uncertainty was present, and what the reviewer decided.

## 1.2 Product position

**MedAI** is the *Medical Imaging Intelligence and Evidence Generation Module*. It validates inputs, performs modality-specific analysis, localizes candidate findings, exposes uncertainty, and emits versioned evidence.

**CHIRON** is the *Model-Agnostic Clinical Harness for Human Review, Workflow Orchestration, and Validation Evidence*. It accepts evidence through stable contracts, applies policies, coordinates review and escalation, records corrections, and produces auditable validation evidence.

Together:

> **MedAI generates structured medical-image evidence. CHIRON governs how that evidence enters human-reviewed clinical and research workflows.**

The immediate product is not “an AI that diagnoses fracture.” The immediate product is a research-ready workflow that lets clinicians inspect, correct, and help validate a wrist-X-ray candidate-finding system without hiding uncertainty or technical failure.

## 1.3 Design objectives

1. Preserve source images and make all derived artifacts traceable.
2. Fail safely on unsupported or poor-quality inputs.
3. Separate screening, localization, classification, and uncertainty rather than collapsing them into a single score.
4. Show the original image before any AI overlay.
5. Record clinician decisions as structured evidence, including uncertainty and partial agreement.
6. Separate engineering validation from clinician-reviewed evidence.
7. Allow models to be replaced without rewriting the clinical workflow.
8. Expand one validated pathway at a time, starting with wrist X-ray.

---

# 2. Scope, claims, and clinical boundary

## 2.1 Initial clinical scope

The first vertical slice supports **wrist radiographs** in a retrospective research workflow. The initial tasks are:

- supported-input and image-quality assessment;
- wrist/body-part, view, and laterality checks;
- broad “possible abnormality” screening;
- fracture candidate detection and localization;
- uncertainty and model-agreement reporting;
- clinician review, correction, and evidence collection.

The system may later support Brain MRI, chest X-ray, and other musculoskeletal examinations, but each modality/task combination must have independent input rules, model bundle, threshold profile, review form, and metrics. A shared CHIRON workflow does **not** imply that one image pipeline is valid for every modality.

## 2.2 Permitted wording

Use wording such as:

- “AI-assisted candidate finding”
- “possible abnormality”
- “no AI-assisted finding”
- “clinician review advised”
- “model disagreement”
- “research-use-only”

Do not use “normal”, “negative”, “diagnosis confirmed”, or treatment recommendations unless a separate, approved clinical process supports those claims. Absence of a detected candidate is not evidence of absence of disease.

## 2.3 Patient-pathway-first rule

Every feature proposal must identify its pathway stage, owner, action, escalation, and evidence of value.

| Required field | Example for wrist X-ray |
|---|---|
| Care pathway stage | Investigation / image interpretation |
| Workflow problem | Potential finding may be missed or require a second look |
| Human owner | Reviewing clinician / radiologist |
| Intervention | Structured AI evidence and review workspace |
| Human review | Required |
| Escalation | Second review or routine clinical pathway |
| Success evidence | Review completion, error categories, sensitivity and false-positive burden |
| Failure evidence | Missed finding, unsafe routing, disagreement, reviewer burden |

A feature must be rejected when it improves only a benchmark number, produces no actionable workflow output, has no accountable human owner, or adds clinician burden without a measurable benefit.

---

# 3. Architecture overview

## 3.1 Four-layer architecture

```text
Clinical Application Layer
  MedAI Imaging Review | AI Finding Inbox | Clinician Review Workspace
  Validation Workspace | Evidence Reports | Future clinical applications
                              ▲
CHIRON Clinical Harness Layer
  Workflow Engine | Case Router | Policy & Guardrails | Schema Validator
  Context Service | Review & Adjudication | Audit | Validation Analytics
  Privacy | Model/Dataset Registry | Interoperability Adapters
                              ▲
Model & Intelligence Layer
  Quality | View/Laterality | Screening | Detector | Segmentation
  Candidate Classifier | Anatomical Guard | Calibration | OOD | Explainability
                              ▲
Infrastructure Layer
  Local Research | Research Server | On-Prem Pilot | Approved Hybrid
  Storage | Identity | Queue | Model Serving | Monitoring | Backups
```

The application layer never consumes proprietary model output directly. It consumes the stable MedAI/CHIRON evidence contract. This isolates user workflows from changes to model providers, architectures, and checkpoint files.

## 3.2 Architectural principles

- **Model-agnostic harness:** every model exposes a common adapter contract.
- **Modality-specific intelligence:** pipeline rules are bound to a modality, anatomy, task, and supported views.
- **Evidence before prose:** structured results are the source of truth; generated narrative may summarize but must not silently alter them.
- **Human review by design:** any candidate, no-finding result in research scope, or technical issue may be routed for review.
- **Immutable traceability:** source image, derived image, model bundle, dataset reference, preprocessing, threshold, and reviewer decision are all versioned.
- **No silent fallback:** model outage, quality failure, unsupported case, policy rejection, and schema error are visible states.

## 3.3 Target repository structure

```text
medai/
  ingestion/          # DICOM/files, metadata, de-identification, validation
  quality_control/    # modality, body-part, view, laterality, artifact, quality gate
  preprocessing/      # photometric conversion, windowing, transforms and logs
  models/              # adapters, quality, screening, detector, classifier, registry
  inference/           # study orchestration, ensemble, calibration, uncertainty
  postprocessing/      # anatomical guard, reconciliation, output sanitization
  explainability/      # overlays, stability testing, exports
  schemas/             # versioned typed contracts
  validation/          # metrics, matching, calibration, subgroup analysis
  reporting/           # case packs, engineering and evidence reports
  governance/          # model/dataset cards and policies
  chiron_integration/  # inbox, feedback, audit and improvement queue contracts

chiron/
  applications/        # inbox, review workspace, validation workspace, analytics
  harness/             # workflow, policy, guardrails, routing, adjudication, audit
  interoperability/    # DICOM/PACS/FHIR/EHR/research-file adapters
  identity/             # authentication, authorization, roles, session audit
  storage/              # cases, reviews, evidence, audit, registry repositories
  api/                  # typed HTTP/API boundary
```

Existing code should be mapped into this target gradually. Do not perform a large rewrite merely to match the directory names.

---

# 4. MedAI imaging pipeline

## 4.1 Study hierarchy

A file is not automatically a complete clinical examination. The platform represents:

```text
Patient reference (pseudonymized)
  └── Study
      ├── Series
      │   ├── Image / view 1
      │   └── Image / view 2
      └── Optional additional series
```

Results must be distinguishable at image, view, series, and study level. Multi-view signals are reconciled; they are not averaged blindly. A suspicious PA view and an inconclusive lateral view, for example, should produce `MULTI_VIEW_CONFLICT` or `CLINICIAN_REVIEW_ADVISED`, not a falsely precise average.

## 4.2 Pipeline stages

| Stage | Purpose | Required output |
|---|---|---|
| 0. Intake | Validate file, metadata, de-identification status | Accepted, rejected, or needs review |
| 1. Quality gate | Determine technical suitability and supported scope | Quality assessment + reason codes |
| 2. Broad screen | High-sensitivity possible-abnormality signal | Screening result, not diagnosis |
| 3. Localization | Produce zero or more candidate regions | Candidate boxes/masks/keypoints |
| 4. Anatomical guard | Test candidate plausibility against expected anatomy | Pass, warning, rejection with log |
| 5. Candidate classification | Independently characterize each candidate | Separate score and status |
| 6. Multi-view reconciliation | Compare evidence across available views | Study-consistency status |
| 7. Uncertainty | Calibrate, assess agreement/stability/OOD | Uncertainty object |
| 8. Evidence emission | Create versioned AI Finding bundle | Typed JSON + artifacts + audit event |

## 4.3 Image intake and quality gate

Supported inputs may include DICOM and approved research image formats (PNG/JPEG/TIFF). For DICOM, inspect modality, body part, study/series/object identifiers, photometric interpretation, dimensions, bit depth, view position, laterality, orientation, and permitted device metadata. Preserve the source unchanged; create a derived research copy only where needed.

The gate assesses corrupt pixels, invalid dimensions, MONOCHROME1 versus MONOCHROME2, crop completeness, blur/motion, exposure, positioning, foreign objects, casts, implants, labels, duplicates, and suspected out-of-distribution input. It returns exactly one status:

`QUALITY_PASS`, `QUALITY_PASS_WITH_WARNING`, `QUALITY_REVIEW`, `QUALITY_FAIL`, or `UNSUPPORTED_INPUT`.

A clinical model must not be executed after `QUALITY_FAIL` unless an authorized, explicitly logged research override is applied. A downstream model must never turn a quality failure into a confident clinical-looking output.

## 4.4 X-ray-specific constraints

Pathology conventions cannot simply be copied into radiography. X-rays are two-dimensional projections of three-dimensional anatomy; anatomy overlaps; exposure and positioning vary; one finding may be visible only in one view; and alignment may matter more than a compact local texture.

For wrist-fracture research, the design may examine candidate patterns such as cortical discontinuity, trabecular disruption, step-off, angulation, displacement, alignment, joint relationships, and soft-tissue swelling. The platform must not claim it evaluates any feature unless that feature is explicitly represented and validated.

Consequences for implementation:

- a bounding box is useful evidence, not a complete representation of an abnormality;
- view and laterality are first-class data, not text labels;
- quality and domain-shift warnings influence routing;
- single-view and multi-view cases have distinct analysis;
- lack of a detection is expressed as `NO_AI_ASSISTED_FINDING`, not “normal”.

## 4.5 Model agreement and uncertainty

The system preserves separate evidence from the screen, detector, candidate classifier, segmentation, anatomical guard, and other views. It must not merge conflicting signals into an opaque score.

Agreement states include `FULL_AGREEMENT`, `PARTIAL_AGREEMENT`, `DETECTOR_CLASSIFIER_CONFLICT`, `SCREENING_DETECTOR_CONFLICT`, `MULTI_VIEW_CONFLICT`, `ANATOMICAL_GUARD_CONFLICT`, `EXPLANATION_CONFLICT`, and `INSUFFICIENT_EVIDENCE`.

Uncertainty is a composite object. Useful methods include calibrated probability, entropy, class margin, ensemble variance, test-time-augmentation consistency, Monte Carlo dropout where appropriate, localization variance, image quality, out-of-distribution score, explanation stability, and multi-view consistency. It must never be reduced to “confidence = clinical certainty.”

## 4.6 Explainability

Grad-CAM and overlays are visual aids, not proof of reasoning. The review UI must show images in this order: original image; AI annotations; explanation overlay; optional segmentation; optional uncertainty map. Store method, source model, source layer, input reference, version, timestamp, stability status, limitations, and artifact reference. If explanation generation fails or is unstable, display `GENERATION_FAILED` or `ATTENTION_UNSTABLE`; do not invent a persuasive overlay.

---

# 5. CHIRON clinical harness

## 5.1 Responsibilities

CHIRON receives evidence, notifies the right reviewer, enforces policy, records decisions, supports escalation/adjudication, and computes evidence metrics. It is deliberately not a replacement for PACS, EHR/HIS, or clinicians.

| Capability | CHIRON responsibility |
|---|---|
| Model routing | Choose an eligible registered model bundle or surface a safe fallback |
| Workflow | Place cases in a queue, assign roles, track state transitions |
| Safety | Validate schemas; enforce research scope, access, and guardrails |
| Context | Assemble only permitted, available clinical context; never invent missing context |
| Review | Capture structured accept/reject/modify/uncertain/defer decisions |
| Governance | Link case to model/dataset/pipeline/threshold versions |
| Evidence | Separate engineering QA from clinician-reviewed validation |
| Audit | Record append-only actions and configuration changes |

## 5.2 Model adapter contract

Every model is wrapped with a common declaration:

```json
{
  "adapter_schema_version": "1.0",
  "model_id": "wrist-fracture-detector",
  "model_bundle_version": "2026.07.26-r1",
  "provider": "internal-research",
  "task": "candidate_localization",
  "supported_modalities": ["XR"],
  "supported_anatomy": ["wrist"],
  "supported_views": ["PA", "AP", "lateral", "oblique"],
  "input_schema": "StudyInput/v1",
  "output_schema": "AIFindingBundle/v1",
  "preprocessing_profile": "xr-wrist-v1",
  "calibration_profile": "pending",
  "deployment_location": "local_research",
  "data_residency": "local-only",
  "approval_status": "EXPERIMENTAL",
  "known_limitations": ["Retrospective research use only"],
  "fallback_behavior": "MANUAL_REVIEW_REQUIRED"
}
```

Allowed status values are `EXPERIMENTAL`, `ENGINEERING_VALIDATED`, `CLINICIAN_REVIEW`, `RETROSPECTIVE_VALIDATION`, `LOCKED_FOR_STUDY`, `RESTRICTED`, `DISABLED`, and `ARCHIVED`. A model is never silently replaced.

## 5.3 Case lifecycle

```text
RECEIVED → VALIDATING_INPUT → QUALITY_REVIEW / READY_FOR_INFERENCE
READY_FOR_INFERENCE → INFERENCE_RUNNING → AI_OUTPUT_READY → REVIEW_QUEUED
REVIEW_QUEUED → UNDER_REVIEW → REVIEW_COMPLETED → VALIDATION_READY
UNDER_REVIEW → SECOND_REVIEW_REQUIRED → ADJUDICATION_REQUIRED → REVIEW_COMPLETED
Any state → DEFERRED / BLOCKED / TECHNICAL_FAILURE
```

Invalid transitions are rejected and logged. Findings within a case are separately `UNREVIEWED`, `ACCEPTED`, `REJECTED`, `MODIFIED`, `UNCERTAIN`, `DEFERRED`, `ESCALATED`, or `ADJUDICATED`.

---

# 6. Data flow and schemas

## 6.1 End-to-end data flow

```text
Source study
  → de-identification and intake validation
  → source image hash + derived image transform log
  → quality gate
  → modality-specific MedAI pipeline
  → versioned AI Finding Bundle
  → CHIRON schema/policy validation
  → case queue and review assignment
  → clinician review / correction / optional second review
  → adjudicated reference where available
  → validation run and evidence report
  → reviewed model-improvement queue (not automatic retraining)
```

## 6.2 Core AI Finding Bundle

```json
{
  "schema_version": "1.0",
  "finding_bundle_id": "afb_01H...",
  "study_id": "study_hash_...",
  "series_id": null,
  "image_ids": ["image_hash_..."],
  "patient_id_hash": "patient_hash_...",
  "modality": "XR",
  "body_part": "wrist",
  "views": ["PA"],
  "laterality": "LEFT",
  "created_at": "2026-07-26T10:00:00Z",
  "pipeline_version": "medai-pipeline-1.0",
  "model_bundle_version": "2026.07.26-r1",
  "dataset_reference": "wrist-retrospective-v0.1",
  "preprocessing_profile": "xr-wrist-v1",
  "quality_assessment": {},
  "screening_result": {},
  "findings": [],
  "study_consistency": {},
  "uncertainty": {},
  "overall_disposition": "CLINICIAN_REVIEW_ADVISED",
  "limitations": [],
  "review_required": true,
  "research_use_only": true,
  "audit_reference": "audit_..."
}
```

Each candidate finding carries its candidate label, anatomy, laterality, view support, nullable bounding box/mask/keypoints, detector/classifier/calibrated scores, localization quality, anatomical plausibility, agreement state, explanation reference, uncertainty level, reason codes, and limitations.

## 6.3 Null semantics

Zero and unavailable are not synonyms. A field may be `0.0` only when a computation returned zero. Otherwise use `null` plus a machine-readable status such as `NOT_COMPUTED`, `NOT_AVAILABLE`, `FAILED`, `UNSUPPORTED`, `REJECTED_BY_GUARD`, or `PENDING`.

```json
{
  "finding_count": 0,
  "max_confidence": null,
  "confidence_status": "NOT_AVAILABLE",
  "attention_status": "ATTENTION_UNSTABLE",
  "clinical_interpretation": "NOT_DETERMINED",
  "review_required": true
}
```

## 6.4 Clinician Review schema

The review captures reviewer pseudonym, specialty, experience level, timestamp, image quality, body-part/view/laterality correctness, finding presence, AI disposition, localization/label/anatomy quality, clinical relevance, reviewer confidence, error categories, structured corrections, and free text.

Mandatory non-binary states are `YES`, `NO`, `PARTLY`, `UNCERTAIN`, and `NOT_APPLICABLE` where relevant. AI disposition is `ACCEPT`, `REJECT`, `MODIFY`, `UNCERTAIN`, `DEFER`, or `SECOND_REVIEW`.

Error categories include false positive/negative, wrong or partial localization, wrong label/laterality/view handling, artifact-related error, image-quality failure, confidence over/under-estimation, model disagreement, explanation off-target/unstable, anatomical-guard failure, unsupported case, missing context, and other.

---

# 7. Governance: models, datasets, and evidence

## 7.1 Dataset governance

Every dataset version must have a dataset card containing source, license, intended use, modality/anatomy/views, label definitions, annotation method and reviewer type, class balance, inclusion/exclusion rules, patient/study/image split details, duplicate/leakage checks, preprocessing/augmentation, limitations, date, and approval status.

When identifiers permit it, splits must be patient-level. Near duplicates and related images must be detected to avoid leakage across train, validation, and test. Datasets may not be mixed without retained provenance.

## 7.2 Model registry and model card

Each model version must record model/bundle ID, task, architecture, checkpoint fingerprint, source-code commit, training and validation dataset versions, preprocessing, class definitions, supported anatomy/views, threshold/calibration profiles, metrics and subgroup metrics, limitations, owner, approval state, creation date, rollback target, and superseding model.

All AI finding bundles reference the exact model bundle. Changing a threshold, preprocessing routine, or calibration is a versioned change because it can change the clinical-review evidence.

## 7.3 Improvement queue

Clinician feedback is valuable but is not automatic training data. Corrections enter a reviewed queue labeled by category: labeling correction, hard negative, missed lesion, localization error, domain shift, quality failure, view/laterality error, artifact, calibration issue, explanation issue, possible leakage, or annotation disagreement. Only de-identified, approved, curated cases may enter a future training dataset.

## 7.4 Engineering evidence versus clinical-review evidence

Engineering evidence consists of reproducible test sets, model performance, pipelines, logs, and failure analysis. Clinical-review evidence consists of reviewer decisions, agreement, adjudication, corrections, review time, and explicitly defined reference rules. Reports must label unreviewed cases `NOT_REVIEWED`; they must not calculate clinician performance metrics from a model’s own labels.

---

# 8. Clinician review and validation methodology

## 8.1 Review workflow

1. Assign a case to an authorized clinician reviewer.
2. Display the original image before overlays.
3. Allow the reviewer to inspect quality, view, laterality, and candidate evidence.
4. Capture accept/reject/modify/uncertain/defer with structured error reasons.
5. Allow correction of label, laterality, anatomy, bounding box/mask, and comments.
6. Where configured, request independent second review without showing the prior decision.
7. Route disagreement to adjudication and record rationale.
8. Include only review status explicitly supported by the evidence in reports.

## 8.2 Error accounting

TP/FP/FN/TN must not be derived solely from an accept/reject button. For image-level screening, compare an AI finding against a defined reference finding. For lesion-level tasks, specify matching rules before analysis: IoU or center-point criterion, anatomical region/laterality match, multiple-lesion assignment, and duplicate-prediction handling.

Store separately:

- classification correctness;
- localization correctness;
- anatomical-region correctness;
- laterality correctness;
- uncertainty appropriateness;
- reviewer agreement.

A correct fracture category with a poor box is not a fully correct localization. A candidate that is found but assigned the wrong subtype must retain both its detection success and subtype error.

## 8.3 Metrics

| Domain | Core metrics |
|---|---|
| Classification | Sensitivity, specificity, precision, NPV, F1, AUROC, AUPRC, confusion matrix |
| Detection | mAP50, mAP50–95, lesion sensitivity, false positives/image, FROC where appropriate |
| Localization | IoU, Dice when masks exist, center distance, anatomy/laterality/view agreement |
| Calibration | Brier score, expected calibration error, reliability plot, slope/intercept |
| Workflow | Acceptance/modification/defer/second-review/adjudication rates, review time, disagreement, quality failures |
| Agreement | Percent agreement, Cohen’s kappa, Fleiss’ kappa, category-specific and localization agreement |

Every metric must report numerator, denominator, sample count, model/dataset/threshold version, exclusions with reasons, unreviewed cases, unresolved cases, and confidence interval where sample size and design make it appropriate.

## 8.4 Subgroup and failure analysis

Analyze, where permitted and adequately sized, by anatomy, laterality, view, image quality, acquisition site/device, age group, cast/implant, exposure, single-versus-multi-view, and in-distribution versus suspected OOD. Failure analysis should highlight recurrent false-positive locations, missed candidates, confidence distribution of errors, explanation instability, disagreement patterns, data gaps, and possible annotation defects.

---

# 9. Safety, privacy, and audit controls

## 9.1 Safety guardrails

1. Never call the result “normal.”
2. Never infer a diagnosis from a heatmap alone.
3. Never use a model score as treatment advice.
4. Never hide disagreement or technical failure.
5. Never change thresholds without versioning.
6. Never train from feedback without curation.
7. Never overwrite source images.
8. Never remove failed cases from a report without documented exclusion.
9. Never turn missing values into zero.
10. Never claim validated generalization beyond validated anatomy and views.
11. Never let a language model silently rewrite structured evidence.
12. Never silently suppress an unsupported input.

## 9.2 Privacy and data handling

De-identify before research export. Remove direct identifiers, hash approved study/patient references, retain only required metadata, version the de-identification routine, and detect burned-in text where possible. A mapping to source identity, if needed, belongs only in an authorized environment. Failure to de-identify blocks export.

Role-based access should separate `RESEARCH_ADMIN`, `ML_ENGINEER`, `DATA_CURATOR`, `CLINICIAN_REVIEWER`, `SENIOR_REVIEWER`, `ADJUDICATOR`, `AUDITOR`, `VIEW_ONLY`, and `SYSTEM_SERVICE`. Least privilege applies; ML engineers must not silently alter clinician decisions.

## 9.3 Audit

Audit events record event ID, timestamp, actor/role, action, object ID/type, prior and new state, model/dataset/threshold version, reason, request trace, outcome, and error information. Examples include import, de-identification, quality failure, inference start/end, assignment, review submission/modification, second review, adjudication, report generation, model/threshold change, and data export. Audit logs should be append-only where practical.

---

# 10. Interoperability and deployment

## 10.1 Interoperability boundary

Target adapters include DICOM/DICOMweb, PACS, FHIR, EHR/HIS, research file import, CSV manifests, and a typed JSON API. Live hospital integration must never be claimed until it is built, approved, tested, and governed. Every adapter declares source/destination, fields, permissions, de-identification policy, retries/timeouts, error handling, audit behavior, and safe fallback.

## 10.2 API outline

```text
POST /api/v1/studies
GET  /api/v1/studies/{study_id}
POST /api/v1/studies/{study_id}/validate
POST /api/v1/studies/{study_id}/infer
GET  /api/v1/studies/{study_id}/findings

GET  /api/v1/cases
POST /api/v1/cases/{case_id}/assign
POST /api/v1/cases/{case_id}/defer
POST /api/v1/cases/{case_id}/escalate

POST /api/v1/reviews
PATCH /api/v1/reviews/{review_id}
POST /api/v1/reviews/{review_id}/submit
POST /api/v1/adjudications
GET  /api/v1/validation/summary
GET  /api/v1/models
GET  /api/v1/datasets
GET  /api/v1/audit
GET  /api/v1/health
GET  /api/v1/readiness
```

All endpoints use typed schemas, authorization, explicit errors, trace IDs, idempotency where relevant, and audit events.

## 10.3 Database outline

Core entities are `PatientReference`, `Study`, `Series`, `Image`, `DerivedImage`, `QualityAssessment`, `Model`, `ModelBundle`, `Dataset`, `DatasetVersion`, `InferenceRun`, `Finding`, `Explanation`, `UncertaintyRecord`, `Case`, `CaseAssignment`, `Review`, `ReviewFinding`, `Correction`, `Adjudication`, `ValidationRun`, `ValidationMetric`, `AuditEvent`, and `ImprovementQueueItem`.

Identifiers are immutable. Historical versions are preserved. Source/derived artifact references are separate. A case may contain many findings and reviews; a validation run records the reference definition and the exact evidence it used.

## 10.4 Deployment stages

| Stage | Allowed use | Key controls |
|---|---|---|
| Local research | Single approved workstation, non-clinical research | Local data, versioned output, no hospital claims |
| Shared research | Team review of de-identified data | Access control, central audit, backups |
| Retrospective pilot | Locked model/dataset with clinician review | Protocol, curated cases, review workflow |
| Prospective observational | Approved observation only | Governance, monitoring, escalation, no autonomous action |
| Clinical pilot | Only after separate approval | On-prem/security/integration/operational controls |

Do not skip from a research demo to clinical production. Deployment maturity is a process of evidence, policy, and operational readiness—not merely software packaging.

---

# 11. Testing, observability, and quality management

## 11.1 Required tests

Maintain unit, schema, integration, pipeline, migration, access-control, audit, failure-path, and regression tests. Mandatory failure paths include corrupted input, unsupported modality/view, missing laterality, MONOCHROME1 inversion, missing checkpoint, model timeout, schema mismatch, null-score handling, explanation failure, detector/classifier conflict, multi-view conflict, duplicate review submission, unauthorized action, audit failure, and validation runs with unreviewed cases.

The system is not adequately tested when only happy paths pass.

## 11.2 Observability

Track inference latency, queue/review latency, model failure rate, quality failure rate, schema failure rate, review completion, model disagreement, suspected OOD rate, attention instability, throughput, storage, and API error rate. Monitoring data must not expose patient identifiers.

## 11.3 Engineering acceptance checklist

An iteration is acceptable only when source images remain unchanged; derived images are distinguishable; unsupported inputs fail safely; null semantics are preserved; model/dataset/preprocessing/threshold versions are traceable; original images precede overlays; conflicts and unstable explanations are visible; reviewers can correct label/location and express uncertainty; review evidence is distinct from engineering evidence; metrics include denominators; unreviewed cases remain visible; and audit events are recorded.

---

# 12. Development roadmap

## 12.1 Prioritized phases

| Priority | Deliverable | Why it comes first |
|---|---|---|
| P0 | Versioned schemas, null semantics, audit event model, research labels, safe unsupported-input behavior | Protects integrity before adding features |
| P1 | Intake/quality gate, model/dataset/preprocessing traceability, clinician review workflow | Establishes a usable research vertical slice |
| P2 | Separate screen/detector/classifier, agreement, uncertainty/calibration, validation analytics | Prevents misleading single-score behaviour |
| P3 | Multi-view support, interoperability adapters, deployment hardening | Adds complexity only after core evidence is reliable |

## 12.2 First complete vertical slice

```text
Wrist X-ray input
→ validation and de-identification status
→ quality/view/laterality assessment
→ screening model
→ fracture-candidate detector
→ anatomical guard
→ uncertainty and agreement
→ AI Finding Bundle
→ CHIRON review queue
→ clinician correction
→ validation summary and evidence report
```

Deliver typed code, schema definitions, migrations, tests, example payloads, failure examples, setup/rollback notes, and a concise TODO list. Do not fabricate model outputs, labels, or clinical metrics.

## 12.3 Decision gates

Before moving to clinician review, lock model/dataset/threshold versions and define inclusion/exclusion and reference/adjudication rules. Before any prospective use, obtain the relevant institutional, privacy, security, and clinical approvals. The technical team must distinguish a prototype’s engineering readiness from any claim of clinical validity.

---

# 13. Implementation prompts for coding agents

## 13.1 Repository audit prompt

```text
You are continuing the MedAI + CHIRON research prototype. Perform a read-only
repository audit before modifying files. This system supports human-reviewed
research evidence and is not an autonomous diagnostic product.

Return: repository tree; entry points; current data and inference flow; model
files/checkpoints; dataset manifests; schemas; review/report workflow; current
tests; hard-coded paths; security/privacy risks; unsafe clinical wording;
null-versus-zero errors; version traceability gaps; disagreement and Grad-CAM
handling; highest-priority defects.

Then propose a file-by-file plan grouped as P0 safety/correctness, P1 schemas
and workflow, P2 validation, P3 interoperability/deployment. For each change:
file path, current problem, change, dependency, test, migration risk, and
clinical input required. Do not change code during this audit. Do not invent
performance, integrations, labels, or clinical readiness.
```

## 13.2 P0 implementation prompt

```text
Implement P0 only, preserving backward compatibility where practical:
1) versioned AI Finding and Clinical Review schemas; 2) explicit null,
unavailable, failed, and unsupported semantics; 3) model, dataset,
preprocessing, and threshold traceability; 4) detector-classifier disagreement
object; 5) research-use-only status; 6) append-only audit events; 7) safe
unsupported-input handling; and 8) tests.

Do not replace models, redesign the complete UI, invent labels, or calculate
clinical metrics from unreviewed cases. If a breaking migration is required,
provide migration and rollback notes plus old-to-new mapping. Report files
changed, tests added/passed, unresolved failures, example JSON, safety impact,
and the next P1 recommendation.
```

## 13.3 Iteration-report template

```text
COMPLETED: functions, files changed, tests passed, evidence generated
PARTIALLY COMPLETED: remaining pieces and risks
NOT IMPLEMENTED: deferred work and reason
BLOCKED: blocker, required input, accountable role
CLINICAL INPUT REQUIRED: question, affected workflow, implementation effect
SAFETY NOTES: mitigations and unresolved risks
VALIDATION STATUS: engineering vs clinician-reviewed evidence, sample count,
model/dataset/threshold versions
NEXT RECOMMENDED ACTION: one highest-priority action and required resources
```

---

# Appendix A. Sample clinician review form

| Section | Required items |
|---|---|
| Reviewer | Pseudonym/ID, specialty, experience level, timestamp |
| Image | Quality, exam/body part, view, laterality, exposure, positioning, artifact impact |
| Finding | Present? AI disposition? label/location/anatomy acceptable? clinical relevance? |
| Corrections | Corrected label, laterality, anatomy, box/mask, free-text note |
| Errors | FP/FN, localization, label, laterality, view, artifact, confidence, disagreement, explanation, unsupported/other |
| Confidence | High, medium, low; uncertainty and defer options |

# Appendix B. Sample risk register

| Risk | Likely harm | Control | Evidence to monitor | Owner |
|---|---|---|---|---|
| Unsupported input processed | Misleading output | Input quality gate and explicit block state | Unsupported-input audit events | Engineering lead |
| Over-trust of overlay | Reviewer anchors on AI | Original image first; explanation limitations | Modification/rejection and usability feedback | Clinical lead |
| Dataset leakage | Inflated performance | Patient-level split and duplicate detection | Dataset-card review | Data steward |
| Silent model change | Irreproducible evidence | Registry and bundle version in every result | Audit and report check | MLOps lead |
| Feedback auto-training | Propagated label bias | Curated improvement queue | Queue approval history | Data steward |

# Appendix C. Minimum model card template

```text
Model ID / Bundle version:
Task and intended use:
Out-of-scope use:
Supported modality, anatomy, and views:
Training/validation datasets and versions:
Preprocessing and threshold/calibration profile:
Evaluation metrics with sample counts:
Known limitations and failure modes:
Subgroup analysis:
Deployment and approval status:
Monitoring requirements:
Owner / review date / rollback target:
```

# Appendix D. Minimum dataset card template

```text
Dataset ID / version / source / license:
Intended use and prohibited use:
Modality, anatomy, views, and population context:
Label definitions, annotator type, and adjudication:
Inclusion/exclusion criteria:
Split method and leakage checks:
Preprocessing and augmentation:
Class balance and missingness:
Limitations, bias considerations, and known artifacts:
Access and retention rules:
```

# Appendix E. Reference status vocabulary

```text
Input: SUPPORTED | UNSUPPORTED | CORRUPT | DEIDENTIFICATION_REQUIRED
Quality: QUALITY_PASS | QUALITY_PASS_WITH_WARNING | QUALITY_REVIEW | QUALITY_FAIL
Evidence: AI_OUTPUT_READY | NO_AI_ASSISTED_FINDING | MODEL_DISAGREEMENT |
          LOW_CONFIDENCE | LOCALIZATION_UNSTABLE | ATTENTION_UNSTABLE |
          TECHNICAL_TUNING_RECOMMENDED | MODEL_UNAVAILABLE | POLICY_BLOCKED
Review: UNREVIEWED | ACCEPTED | REJECTED | MODIFIED | UNCERTAIN | DEFERRED |
        ESCALATED | ADJUDICATED | NOT_REVIEWED
Value: 0.0 only when computed; otherwise null + NOT_COMPUTED / NOT_AVAILABLE /
       FAILED / UNSUPPORTED / REJECTED_BY_GUARD / PENDING
```

---

## Closing statement

This first edition intentionally favors a traceable, clinically reviewable wrist-X-ray pathway over inflated platform claims. Its value is not that it promises autonomous interpretation. Its value is that it makes AI evidence inspectable, correctable, measurable, and progressively validatable while retaining the human clinician as the decision-maker.
