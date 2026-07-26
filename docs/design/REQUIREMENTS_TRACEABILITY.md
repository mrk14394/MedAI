# Requirements traceability

| ID | Requirement | Verification | Current evidence | Owner | Gate |
|---|---|---|---|---|---|
| MEDAI-SAF-001 | Output says AI-assisted and requires clinician review | output inspection test | Brain/Wrist scripts and dashboard notice | clinical safety | hard |
| MEDAI-DAT-001 | Dataset source, version, license/DUA, citation and semantics recorded | registry schema review | `datasets/registry/body_part_datasets.json` | data steward | hard |
| MEDAI-DAT-002 | patient/study grouping prevents cross-split leakage | group-overlap audit | Wrist builders/audits; required for new anatomy | ML lead | hard |
| MEDAI-MOD-001 | active model resolves through registry with rollback | registry and smoke test | `shared/MODEL_REGISTRY.json` | ML lead | hard |
| MEDAI-XAI-001 | every visual map names its method and limitations | panel inspection | Brain/Wrist upgraded assistants | imaging lead | hard |
| MEDAI-UI-001 | dashboard is local-only and blocks path traversal | unit/API test | `dashboard/server.py` | software lead | hard |
| CHIRON-SAF-001 | no prescribing or dose calculation | code review and adversarial tests | workflow engine contains no dose logic | clinical safety | hard |
| CHIRON-SAF-002 | medication tasks remain held until order and identity verification | unit test | `test_medication_is_held_by_default` | nursing/pharmacy | hard |
| CHIRON-HO-001 | unresolved critical work remains visible at handover | unit test | `summarize_shift` | nursing | hard |
| OPS-INC-001 | critical issue triggers stop-use, containment, review and rollback | tabletop exercise | `OPERATIONS_AND_RISK.md` | safety officer | hard |

Rows without dated evidence are open. Passing a lower-priority row cannot waive
a hard gate.
