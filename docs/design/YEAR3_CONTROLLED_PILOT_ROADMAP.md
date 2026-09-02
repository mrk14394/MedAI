# MedAI Year-3 Controlled Pilot Roadmap

Updated: 2026-09-02

## Deadline and target outcome

The team is in Year 3, semester 1 finals. The planning window is approximately
4-6 months, with the exact academic deadline to be replaced by the official
university calendar date when confirmed.

The deadline target is **a controlled hospital shadow-mode pilot**, not routine
diagnostic use, autonomous diagnosis, commercial release, or regulatory
approval. In shadow mode, MedAI may process real workflow inputs under an
approved protocol, but its output must not alter diagnosis or treatment. An
accountable clinician retains all decisions.

Success before the Year-3 deadline means all of the following exist:

- one narrowly defined intended use and target population;
- one frozen model, preprocessing configuration, threshold, and software build;
- source-stratified locked testing plus independent retrospective evaluation;
- a qualified-clinician reference standard and adjudicated error review;
- ethics, data-use, privacy, hospital IT, and clinical-owner approvals required
  by the participating institution;
- local deployment with authentication, authorization, audit logging,
  pseudonymous case handling, rollback, backup, and incident stop rules;
- a prospective shadow-mode protocol with predefined endpoints and stop rules;
- a regulatory/QMS gap assessment and a documented route for Thai SaMD
  classification and registration after the pilot.

If approvals are not complete, the fallback deliverable is an offline,
retrospective hospital evaluation package. The deadline must never be used to
bypass ethics, privacy, security, clinical, or regulatory review.

## Version-one product scope

The critical path is a **local, clinician-only wrist-fracture second-reader and
worklist-triage aid for wrist radiographs**. It highlights suspected fracture
regions and prepares a review record. It does not issue a final diagnosis,
recommend treatment, discharge a patient, or hide a study from review.

Before external data collection, the clinical owner must freeze:

- age range and inclusion/exclusion criteria;
- accepted projections, devices, and image-quality boundaries;
- whether the output only informs review or also prioritizes a worklist;
- unit of analysis (patient, study, image, and/or lesion);
- required sensitivity, specificity, false positives per image, abstention,
  latency, and confidence intervals;
- failure behavior for unsupported anatomy, modality, view, artifacts, implants,
  casts, low image quality, missing views, and out-of-distribution inputs.

Brain, MURA abnormality classification, nine-class GRAZ expansion, and broad
multi-anatomy claims continue as research tracks but cannot block the v1 pilot.
They require separate intended-use, evidence, and regulatory decisions before
clinical use.

## Current baseline

- Web and Windows entry points exist and run locally.
- DICOM, TIFF, and common image inputs are normalized to metadata-free PNG for
  inference; formal production de-identification validation remains open.
- Model registry, provenance, QA, review packs, feedback import, and clinical
  metrics tooling exist.
- The historical active Wrist v4 model has contaminated evidence and is a
  rollback reference only; clean Wrist v6 was rejected after its locked test.
- Anatomy v9 is training on audited FracAtlas plus GRAZ data. It remains a
  candidate until source-stratified locked tests and review gates complete.
- No current model is authorized for clinical decision-making.

## Critical path and calendar

| Window | Required result | Exit gate |
|---|---|---|
| Weeks 0-2 | Finish Anatomy v9 training/locked tests; select or reject the v1 candidate; freeze provisional intended use | No registry promotion unless predeclared technical gates pass |
| Weeks 0-4 | Recruit clinical PI, domain readers, hospital IT/privacy contact, and quality/regulatory owner | Named accountable owners accept scope and stop rules |
| Weeks 2-6 | Finalize protocol, reference-standard process, sample-size plan, DUA, ethics submission, and Thai SaMD classification consultation | Written approvals or documented pending status; no patient data before authorization |
| Weeks 4-10 | Complete production security and traceability hardening; rehearse installation/rollback on synthetic data | Verification report, threat review, SBOM, backup/restore and incident tabletop pass |
| Weeks 6-12 | Run independent retrospective evaluation on unseen institutional data | Locked analysis with confidence intervals and clinician-adjudicated errors |
| Weeks 10-18 | Remediate only through controlled change requests, re-freeze, and repeat affected verification | No silent model, threshold, preprocessing, or UI change |
| Weeks 14-22 | Install for approved shadow mode and train users | Site acceptance, access control, log review, downtime and stop-use drills pass |
| Weeks 18-24 | Run prospective shadow-mode pilot and produce final evidence report | Protocol endpoints, safety events, overrides, latency and failure slices reported |

Ethics and institutional review are external dependencies and may extend the
calendar. Work continues on synthetic and authorized retrospective data while
waiting, but no team member or agent may route around those approvals.

## Parallel agent paths

Each path has separate file ownership so multiple agents can work without
overwriting one another. Changes that alter intended use, thresholds, datasets,
or an active registry role require a cross-path review.

### Path A - Model and evidence

Primary folders: `anatomy/`, `wrist/`, `shared/runs/`

- complete Anatomy v9 and its one-time locked evaluation;
- compare source-specific results with literature without making unmatched SOTA
  claims;
- run predeclared baselines/ablations only on training and validation data;
- add bootstrap confidence intervals and failure slices;
- propose a candidate, but never promote it automatically.

Deliverable: frozen candidate evidence bundle with checkpoint checksum, dataset
lineage, config, metrics, plots, errors, limitations, and explicit decision.

### Path B - Data, privacy, and reference standard

Primary folders: `datasets/registry/`, `docs/data/` (create when needed)

- maintain source, license/DUA, citation, checksum, patient/study grouping, and
  permitted-use records;
- define hospital intake, de-identification verification, access, retention, and
  deletion procedures;
- create the reader/adjudication workflow without fabricating expert labels;
- audit exact and derived duplicates before any split is opened.

Deliverable: approved dataset dossier, split manifest, privacy checklist, reader
form, and adjudication log.

### Path C - Clinical protocol and human factors

Primary folders: `docs/design/`, `validation/clinical/` (create when approved)

- narrow the intended use with the clinical PI;
- complete `CLINICAL_EVALUATION_PROTOCOL.md` and predefine endpoints;
- design human-alone versus human-plus-AI or shadow-mode workflow measures;
- evaluate alert fatigue, false reassurance, overrides, usability, and downtime;
- maintain patient-safety stop rules.

Deliverable: signed protocol package, statistical analysis plan, case-report
forms, user training, and pilot report. Agents draft; accountable clinicians
approve.

### Path D - Product, integration, and cybersecurity

Primary folders: `dashboard/`, `release/`, `shared/medai_extensions/`

- add authenticated roles, least privilege, immutable audit events, encryption,
  safe session/case isolation, and retention controls;
- validate DICOM transfer syntaxes and metadata removal on representative data;
- build PACS/DICOM integration only in a hospital-approved test environment;
- implement signed artifacts, dependency/SBOM tracking, backup, rollback,
  health checks, and safe offline failure;
- conduct security and malformed-input testing.

Deliverable: versioned release candidate, installation qualification, security
report, operator manual, and rollback package.

### Path E - QMS and regulatory readiness

Primary folders: `docs/qms/`, `docs/regulatory/` (create as controlled folders)

- prepare the Thai FDA SaMD screening and risk-classification question set;
- establish document/change control, design inputs/outputs, traceability,
  verification, risk management, CAPA, complaint, and post-market procedures;
- map applicable requirements to ISO 13485, ISO 14971, IEC 62304, IEC
  81001-5-1, usability, privacy, and local institutional requirements;
- record regulatory advice; never self-certify or imply approval.

Deliverable: regulatory strategy, QMS gap assessment, risk-management file,
requirements traceability matrix, and submission-ready document inventory.

### Path F - Independent verification and release control

Primary folders: `tests/`, `tools/`, `docs/verification/` (create when needed)

- maintain independent system, regression, performance, security, and recovery
  tests;
- verify model/config hashes and reproduce the release from a clean machine;
- test case mix-ups, unsupported inputs, corrupt files, disk exhaustion,
  interrupted processing, unavailable GPU, and rollback;
- issue the release verdict independently of the model developer.

Deliverable: dated verification report with pass/fail evidence, unresolved
defects, residual risks, and release recommendation.

## Shared coordination rules

1. Every agent starts from this roadmap and declares one path and exact file
   ownership before editing.
2. Raw medical data, credentials, PHI, and restricted datasets are never added
   to Git or sent to external services.
3. Every change is a focused commit with tests, evidence paths, and a rollback
   note. Unrelated dirty-worktree changes are preserved.
4. Model, threshold, preprocessing, intended-use, ontology, and clinical wording
   changes are controlled changes, not cosmetic edits.
5. Only the designated release owner edits active model roles. A passing metric
   alone never authorizes promotion.
6. Agents may draft clinical, legal, or regulatory documents but may not sign,
   approve, invent expert evidence, or represent regulator/institution approval.
7. A cross-path integration review occurs at least weekly; the critical-path
   board records owner, status, blocker, evidence, and next gate.

Suggested branch or task labels:

- `pilot/model-evidence`
- `pilot/data-privacy`
- `pilot/clinical-protocol`
- `pilot/product-security`
- `pilot/qms-regulatory`
- `pilot/independent-verification`

## Pilot release gates

### Gate 0 - Research candidate

- dataset and split audits pass;
- locked source-specific metrics complete;
- no unresolved test leakage;
- candidate is not active and has no clinical claim.

### Gate 1 - Retrospective evaluation ready

- intended use and protocol frozen;
- independent institutional cohort authorized;
- reference-standard and statistical plans approved;
- model, configuration, and analysis code locked.

### Gate 2 - Shadow installation ready

- retrospective endpoints and confidence intervals reported;
- critical failure modes reviewed by clinicians;
- privacy/security/IT verification complete;
- site acceptance, rollback, downtime, and incident drills pass;
- required institutional approvals are documented.

### Gate 3 - Shadow pilot complete

- prospective endpoints and deviations reported;
- safety events, overrides, abstentions, alert burden, and failures reviewed;
- no output affected care outside the approved protocol;
- accountable owners decide stop, revise, continue research, or begin a formal
  regulatory submission path.

No gate in this roadmap authorizes autonomous use or routine clinical diagnosis.

## External dependencies requiring people and institutions

Agents cannot supply or approve these items:

- clinical PI and qualified radiologist/orthopedic readers;
- hospital authorization, IT/security review, DUA and privacy assessment;
- research ethics/IRB approval and informed-consent/waiver determination;
- representative independent data and reference-standard adjudication;
- Thai FDA classification/registration advice and decisions;
- QMS certification or other third-party conformity assessment.

The project team should contact potential clinical and regulatory owners during
Weeks 0-2. Waiting until the model is perfect makes the Year-3 target unlikely.

## Authority and references

- Thai FDA SaMD screening: https://medical.fda.moph.go.th/samd-head/category/samd-01
- Thai FDA SaMD risk classification: https://medical.fda.moph.go.th/samd-head/category/samd-02
- Thai FDA SaMD registration: https://medical.fda.moph.go.th/samd-head/category/samd-03
- IMDRF SaMD clinical evaluation: https://www.imdrf.org/sites/default/files/docs/imdrf/final/technical/imdrf-tech-170921-samd-n41-clinical-evaluation_1.pdf
- ISO 13485 quality management: https://www.iso.org/standard/59752.html
- ISO 14971 risk management: https://www.iso.org/standard/72704.html
- IEC 62304 software life cycle: https://webstore.iec.ch/en/publication/22794
- IEC 81001-5-1 health-software cybersecurity: https://webstore.iec.ch/en/publication/63293

These references guide planning. Applicable legal and regulatory requirements
must be confirmed by the institution, qualified advisers, and Thai FDA.
