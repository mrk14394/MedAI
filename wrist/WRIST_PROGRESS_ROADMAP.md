# Wrist Progress Roadmap

Updated: 2026-07-22

## Main path

1. Use the group-isolated dataset: `datasets/wrist_merged_v6_group_clean/data.yaml`.
2. Train from generic weights with `wrist/scripts/train_wrist_v6_group_clean.py`.
3. Evaluate with `wrist/scripts/evaluate_wrist_model.py`; never select a model from mAP50 alone.
4. Keep `wrist_merged_v4` active until a candidate passes the full promotion gates.
5. Run local inference with `wrist/run_wrist_assistant_upgraded.ps1`.
6. Run engineering QA with `wrist/run_wrist_qa.ps1`.
7. Build expert cases with `wrist/build_wrist_review_pack.ps1` and import completed review with `wrist/scripts/import_wrist_expert_feedback.py`.

## Capability parity status

| Capability | Wrist status |
|---|---|
| Local detector and scan history | Complete |
| Model registry + rollback | Complete; v4 remains active |
| Dataset leakage audit/provenance | Complete |
| Detection + clinical operating metrics | Complete |
| Input/domain guard | Complete, flag-only |
| Explainability + review panel | Complete |
| Engineering QA and shortlist | Complete |
| Expert review/feedback loop | Complete |
| Exact-hash v5 | Rejected: 689 source/patient groups crossed splits |
| Group-isolated v6 training | Pending/active |
| Held-out v6 acceptance | Pending training completion |
| Prospective clinical validation | Not performed |

## Deliberate non-goals

- No classifier is added merely to mirror Brain architecture; Wrist currently has no justified subtype label set for a second-stage classifier.
- Input heuristics do not suppress predictions silently.
- Expert feedback never changes labels, thresholds, or active models automatically.
- Higher-resolution or larger models are considered only after the clean YOLO11s baseline identifies a real bottleneck.

## Safety statement

Outputs are review aids. No model metric here establishes diagnostic accuracy, clinical effectiveness, or suitability for autonomous use.
