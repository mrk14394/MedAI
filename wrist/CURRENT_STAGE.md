# Wrist current stage

Updated: 2026-07-22

## Active runtime

- Role: `wrist_detection_primary`
- Active/rollback model: `wrist_merged_v4`
- Rejected run: `wrist_v5_clean_yolo11s` (stopped in epoch 1 after source-identity leakage audit)
- Candidate: `wrist_v6_group_clean_yolo11s`
- Candidate is not registered or active yet.

## Dataset lineage

- Source: `datasets/wrist_merged_v4` (read-only historical source)
- Exact-hash intermediate: `datasets/wrist_merged_v5_clean` (not approved for training)
- Group-isolated candidate dataset: `datasets/wrist_merged_v6_group_clean`
- Audit: `datasets/wrist_merged_v6_group_clean/audit_summary.json`
- Provenance: `datasets/wrist_merged_v6_group_clean/provenance_manifest.json`

The historical v4 test result is contaminated by exact and augmented/patient-related cross-split leakage. v5 removed exact duplicates only and was rejected after a second-pass audit found 689 source/patient identity groups crossing splits. v6 assigns every known identity group to one split using test > valid > train precedence.

## Reproducible commands

```powershell
# Current assistant
.\wrist\run_wrist_assistant_upgraded.ps1 -PatientId WRIST-DEMO -Device cpu

# QA latest session
.\wrist\run_wrist_qa.ps1

# Train or resume clean candidate
.\wrist\run_train_wrist_v6_group_clean.ps1
.\wrist\run_train_wrist_v6_group_clean.ps1 -Resume

# Evaluate candidate after training
.\venv\Scripts\python.exe .\wrist\scripts\evaluate_wrist_model.py `
  --weights .\shared\runs\detect\wrist_v6_group_clean_yolo11s\weights\best.pt `
  --data .\datasets\wrist_merged_v6_group_clean\data.yaml `
  --split test --name v6_group_clean_test

# Optional watchdog for an already-running training process; evaluates only
# after that process exits successfully and never changes the active registry.
.\wrist\watch_and_evaluate_wrist_v6.ps1 -TrainingProcessId <PID>
```

## Visual output order

Each successful session now provides a Brain-style 2x2 review panel and ordered folders:

1. `00_visual_review` - original, AI boxes, box-derived attention, and detector Grad-CAM in one image
2. `01_originals` - untouched source radiographs
3. `02_ai_findings` - readable numbered boxes and confidence labels
4. `03_non_gradcam` - high-contrast box-derived clinical segments
5. `04_gradcam` - detection-conditioned detector Grad-CAM, or an explicit unavailable/no-finding message

Grad-CAM is generated from detector gradients at Wrist target layer 16. The review output retains only the connected gradient component overlapping the top retained finding and records an attention-concentration QC result. It remains an attention aid, not fracture segmentation.

The Excel report opens on `Image Summary` and includes frozen/filterable high-contrast headers and fitted columns.

## Known boundary

Technical held-out evaluation and expert review tooling are available. Prospective clinical validation has not been performed, so the system remains a clinician-review aid only.

The v6 candidate training environment is intentionally pinned; see `wrist/TRAINING_ENVIRONMENT.md`. Newer upstream packages require an isolated compatibility run after model acceptance.
