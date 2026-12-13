# Wrist current stage

Updated: 2026-08-31

## Active runtime

- Role: `wrist_detection_primary`
- Active/rollback model: `wrist_merged_v4`
- Rejected run: `wrist_v5_clean_yolo11s` (stopped in epoch 1 after source-identity leakage audit)
- Rejected candidate: `wrist_v6_group_clean_yolo11s` (completed 100 epochs and held-out evaluation on 2026-07-27)
- v6 evaluation, plots, lineage, and split provenance are retained for documentation.
- Storage cleanup (2026-11-18) retained the v4 dataset and active best checkpoint. Historical v1/v2/v5/v6 image copies and superseded checkpoints were removed from local storage. Historical split configs, annotations and provenance remain; historical runs need their image trees and checkpoints restored before rerunning.

v6 was not promoted because mAP50-95 regressed from 0.5214 to 0.4410 and
sensitivity at specificity >= 0.90 regressed from 0.9687 to 0.9169 versus the
same-split v4 reference. The v4 comparison remains contaminated historical
evidence and is not a clean clinical benchmark.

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

# Build metrics only after qualified expert feedback is available
.\wrist\run_clinical_metrics.ps1 -InputCsv "path\to\validated_wrist_expert_feedback.csv"
```

Do not retrain/tune against or repeatedly re-evaluate the frozen v6 test split.
The historical training/evaluation commands remain in version control only for
reproducibility.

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

Stage 3.5 metrics tooling is available, but expert-derived metric values are not.

The v6 candidate training environment is intentionally pinned; see `wrist/TRAINING_ENVIRONMENT.md`. Newer upstream packages require an isolated compatibility run after model acceptance.
