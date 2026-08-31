# MedAI Capability Audit

Generated: `2026-08-31T19:32:26.258137+00:00`

Tooling parity is reported separately from clinical evidence. A model can have a complete review workflow and still be unsafe to promote.

## Status summary

| Module | Lifecycle | Tooling stage | Evidence stage | Parity | Governance |
|---|---|---|---|---:|---|
| Brain | active_research | 3.5 tooling ready | 3.3 review pack generated; expert feedback not returned | 9/12 | Active research workflow; not clinical-grade |
| Wrist | active_research_with_rollback_model | 3.5 tooling ready | 2 technical evaluation; expert feedback absent | 9/12 | v6 clean candidate rejected; contaminated v4 retained as rollback only |
| Anatomy | experimental_candidate_only | 2 experimental evaluation | 2 rejected technical candidate | 3/12 | v7 and v8 are DO NOT REGISTER / DO NOT PROMOTE |
| Tumor | legacy_compatibility | legacy | legacy; superseded by Brain | N/A | Excluded from parity target; Medical5 model is deprecated |

## Capability matrix

| Capability | Stage | Brain | Wrist | Anatomy | Tumor |
|---|---:|---:|---:|---:|---:|
| Local inference workflow | 1 | YES | YES | BLOCKED | N/A |
| Versioned active-model governance | 1 | YES | YES | BLOCKED | N/A |
| Dataset/run provenance | 2 | YES | YES | YES | N/A |
| Held-out technical evaluation | 2 | YES | YES | YES | N/A |
| Case-level engineering QA | 3.1 | YES | YES | BLOCKED | N/A |
| Expert review pack and template | 3.2 | YES | YES | BLOCKED | N/A |
| Validated expert-feedback import | 3.4 | YES | YES | BLOCKED | N/A |
| Expert-review clinical metrics tooling | 3.5 | YES | YES | BLOCKED | N/A |
| Automated regression tests | platform | YES | YES | YES | N/A |
| Completed qualified-expert ground truth and metrics | 4 | BLOCKED | BLOCKED | BLOCKED | N/A |
| Independent external validation | 5 | BLOCKED | BLOCKED | BLOCKED | N/A |
| DICOM and privacy/anonymization workflow | 5 | BLOCKED | BLOCKED | BLOCKED | N/A |

## Blocking details

### Brain

- **Completed qualified-expert ground truth and metrics:** Qualified expert-completed ground truth has not been returned
- **Independent external validation:** No independent patient/study-grouped external cohort
- **DICOM and privacy/anonymization workflow:** Local DICOM/TIFF ingestion now strips metadata and deletes raw staging files, but formal de-identification validation is not complete

### Wrist

- **Completed qualified-expert ground truth and metrics:** Qualified expert review has not been completed
- **Independent external validation:** No independent patient/study-grouped external cohort; historical v4 evidence is contaminated
- **DICOM and privacy/anonymization workflow:** Local DICOM/TIFF ingestion now strips metadata and deletes raw staging files, but formal de-identification validation is not complete

### Anatomy

- **Local inference workflow:** No candidate passed localization and safety gates
- **Versioned active-model governance:** No active role is allowed until a candidate passes promotion gates
- **Case-level engineering QA:** No promoted candidate; next workflow requires region guard and case-level QA
- **Expert review pack and template:** Deferred until localization gates pass
- **Validated expert-feedback import:** No approved review pack/schema yet
- **Expert-review clinical metrics tooling:** Shared adapter exists but there is no approved Anatomy review cohort
- **Completed qualified-expert ground truth and metrics:** No clinician error review
- **Independent external validation:** No patient/study-grouped independent external cohort
- **DICOM and privacy/anonymization workflow:** Not implemented

## Safety boundary

This audit is an engineering inventory. It does not establish diagnostic performance, regulatory readiness, or permission for autonomous clinical use.
