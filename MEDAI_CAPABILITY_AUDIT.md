# MedAI Capability Audit

Generated: `2026-09-01T04:11:42.882391+00:00`

Tooling parity is reported separately from clinical evidence. A model can have a complete review workflow and still be unsafe to promote.

## Status summary

| Module | Lifecycle | Tooling stage | Evidence stage | Parity | Governance |
|---|---|---|---|---:|---|
| Brain | active_research | 3.5 tooling ready | 3.3 review pack generated; expert feedback not returned | 9/12 | Active research workflow; not clinical-grade |
| Wrist | active_research_with_rollback_model | 3.5 tooling ready | 2 technical evaluation; expert feedback absent | 9/12 | v6 clean candidate rejected; contaminated v4 retained as rollback only |
| Anatomy | experimental_candidate_only | 3.5 experimental tooling ready | development validation only; gates unmet; expert feedback absent | 9/12 | V10 natural selected for local experimental use; V9 retained as reference; validation gates unmet; not clinically approved |
| Tumor | legacy_compatibility | legacy | legacy; superseded by Brain | N/A | Excluded from parity target; Medical5 model is deprecated |

## Capability matrix

| Capability | Stage | Brain | Wrist | Anatomy | Tumor |
|---|---:|---:|---:|---:|---:|
| Local inference workflow | 1 | YES | YES | YES | N/A |
| Versioned model governance | 1 | YES | YES | YES | N/A |
| Dataset/run provenance | 2 | YES | YES | YES | N/A |
| Held-out technical evaluation | 2 | YES | YES | YES | N/A |
| Case-level engineering QA | 3.1 | YES | YES | YES | N/A |
| Expert review pack and template | 3.2 | YES | YES | YES | N/A |
| Validated expert-feedback import | 3.4 | YES | YES | YES | N/A |
| Expert-review clinical metrics tooling | 3.5 | YES | YES | YES | N/A |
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

- **Completed qualified-expert ground truth and metrics:** No clinician error review
- **Independent external validation:** No patient/study-grouped independent external cohort
- **DICOM and privacy/anonymization workflow:** Local DICOM/TIFF ingestion now strips metadata and deletes raw web staging files, but formal de-identification validation is not complete

## Safety boundary

This audit is an engineering inventory. It does not establish diagnostic performance, regulatory readiness, or permission for autonomous clinical use.
