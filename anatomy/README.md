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

## Multi-source v9 training

Anatomy v9 adds two deliberately separate capabilities:

- fracture localization trained jointly from FracAtlas v7 and the
  patient-isolated GRAZPEDWRI-DX subset; and
- MURA v1.1 study-level abnormality classification with a seven-region anatomy
  head. MURA labels are never treated as fracture boxes.

Build, train, and run the locked FracAtlas/GRAZ tests after training:

```powershell
.\anatomy\run_train_anatomy_multisource_v9.ps1
```

Audit MURA without extracting it:

```powershell
python anatomy\scripts\mura_v11_zip.py C:\path\to\MURA.zip
```

Train MURA only after reviewing the Stanford terms that apply to the operator:

```powershell
.\anatomy\run_train_mura_v11.ps1 `
  -Archive C:\path\to\MURA.zip `
  -AcknowledgeStanfordResearchTerms
```

Both trainers write config, provenance, metrics, figures, checkpoints, logs,
and evaluation artifacts under `shared/runs/anatomy/`. Neither trainer changes
the active model registry.
