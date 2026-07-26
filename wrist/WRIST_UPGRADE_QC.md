# Wrist upgrade QC gate

Updated: 2026-07-22

Pass threshold: 9.3/10. A pending item receives no credit; the score is not rounded up.

| Gate | Weight | Status | Evidence |
|---|---:|---|---|
| Exact-content isolation | 1.0 | Pass | 28,514 rows and 28,514 unique SHA-256 hashes; zero cross-split hashes |
| Known source/patient isolation | 1.0 | Pass | zero cross-split identities in the v6 manifest; HBFMID/BoneFracture patient-ID limitation is documented |
| Image/label integrity | 1.0 | Pass | 28,514 image/label pairs present; Ultralytics train/valid/test scans report zero corrupt files |
| Reproducible training lineage | 1.0 | Pass | generic YOLO11s hash, dataset audit, deterministic seed, and run settings retained |
| Held-out v6 candidate metrics | 1.0 | Pending | fresh training is active; untouched test evaluation runs automatically after successful completion |
| Promotion/operating-point decision | 1.0 | Pending | candidate cannot be activated until sensitivity/specificity, FP burden, and localization gates pass |
| Runtime and failure contracts | 1.0 | Pass | end-to-end smoke exits 0; no-input run exits 3; model/process errors are visible |
| QA and expert review loop | 1.0 | Pass | QA report, shortlist, review pack, and feedback import are available; no automatic retraining |
| Safety and traceability | 1.0 | Pass | input guard, model hash/name, scan manifest, Brain-style 2x2 dual-heatmap panels, explicit no-signal output, Grad-CAM concentration QC, and assist-only language verified |
| Regression and rollback | 1.0 | Pass | 9/9 tests, positive/no-retained-finding visual smoke, QA/review-pack, Python/JSON/PowerShell checks, active v4 rollback retained |

Current engineering score: **8.0/10 — not yet a release pass**.

The score can reach at least 9.3 only after the two pending model gates are supported by the group-isolated held-out result. Brain and Wrist mAP values are not directly comparable because the anatomy, labels, class structure, and datasets differ. Capability parity is assessed by equivalent controls and evidence, not by forcing equal raw metric values.

This is technical QA for an AI-assisted review workflow, not prospective clinical validation or a diagnostic-performance claim.
