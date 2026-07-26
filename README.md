# MedAI

## Primary Workflow

brain/ is now the primary folder for brain imaging work.

Priority order:
1. Brain localization / detection first
2. Brain classification second
3. Optional explainability and review support after prediction quality is stable

Use brain/ when you want the most current and most reliable brain workflow.

## Folder Roles

### brain/
Current main path for brain MRI and brain lesion work.

Use this folder for:
- detector training
- detector inference
- review-needed workflow
- explainability experiments tied to the newer brain detector

### tumor/
Legacy compatibility path.

Keep this folder only for:
- older Medical 5 experiments
- backward compatibility
- reference scripts that should not be treated as the main brain workflow

New work should prefer brain/.

### wrist/
Wrist fracture workflow.

### dashboard/
Local-only Brain/Wrist review console. Start it from PowerShell:

```powershell
.\dashboard\run_dashboard.ps1
```

Then use `http://127.0.0.1:8765`. Use pseudonymous case references only.

### chiron/
Safety-bounded medicine-ward checklist and handover prototype. It does not
prescribe, calculate doses, or authorize care.

### anatomy/
Governed expansion to other body regions. The first candidate is a non-active
FracAtlas v7 fracture-localization engineering baseline.

## Brain Roadmap

Near-term direction:
1. Make localization reliable
2. Reduce false negatives without flooding reviewers
3. Tune review-needed rules using real cases
4. Add classification as stage 2 only after localization is stable

## Practical Rule

If you are not sure where to start for brain work, start here:
- brain\\run_brain_assistant_upgraded.ps1
- brain\\run_train_brain_detector_gpu.ps1


## Capabilities and Stage

See MEDAI_CAPABILITIES_AND_STAGE.md for current capability level, stage, roadmap, and safety warnings.

Design authority and release gates are indexed in `docs/design/README.md`.
Dataset licenses, citations, and access restrictions are in
`datasets/registry/body_part_datasets.json`.
