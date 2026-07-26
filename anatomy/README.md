# Multi-anatomy expansion

The first expansion baseline uses FracAtlas v7 to learn one-class fracture
localization across hand, shoulder, leg, hip, and mixed musculoskeletal
radiographs. It is deliberately a candidate, not an active clinical model.

Why one shared baseline first:

- the dataset provides one fracture ontology across several regions;
- shared training gives a measurable engineering baseline before the smaller
  hip/shoulder subsets are split into underpowered standalone models;
- anatomy-specific input guards, calibration, external validation, and
  clinician review are still required before any body-region module is active.

Build:

```powershell
python anatomy\scripts\build_fracatlas_v7.py
```

Train:

```powershell
.\anatomy\run_train_fracatlas_v7.ps1
```

The source does not expose patient identifiers. Exact byte duplicates are kept
within one split, but patient-level separation cannot be proven. Therefore this
baseline may support engineering comparison only, not a clinical-performance
claim.
