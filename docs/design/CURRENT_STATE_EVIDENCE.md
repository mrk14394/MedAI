# Current-state evidence

Snapshot: 2026-07-27

| Capability | Current evidence | State | Next gate |
|---|---|---|---|
| Brain local assistant | detector registry, optional classifier, input/anatomical guards, structured reports, multi-panel visual review | research prototype | locked external clinical evaluation |
| Wrist local assistant | detector registry, input guard, structured reports, heatmaps, v4 active with v6 candidate QC | research prototype | held-out comparator and expert review |
| CHIRON | medicine-ward checklist engine and draft template | early prototype | multidisciplinary local approval and simulated-use study |
| Dashboard | local-only Brain/Wrist launcher, status, artifacts and logs | engineering prototype | browser E2E and representative inference smoke |
| Other anatomies | governed dataset registry; FracAtlas approved for intake | discovery/intake | leakage audit, ontology, baseline, clinician protocol |

Evidence levels:

- **engineering evidence**: unit/smoke tests and reproducible outputs;
- **analytical evidence**: locked dataset results with confidence intervals;
- **clinical evidence**: representative clinician-reviewed study;
- **deployment evidence**: monitored use under approved governance.

Current components must not be described as clinically validated unless the
clinical-evidence row is satisfied by an approved protocol and report.
