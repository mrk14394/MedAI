# Wrist v6 promotion decision

Decision date: 2026-07-27
Decision: **DO NOT PROMOTE**
Active model remains: `wrist_merged_v4`
Candidate evidence retained for `wrist_v6_group_clean_yolo11s`. The local candidate checkpoint was removed during storage cleanup on 2026-11-18.

Both models were evaluated on the same 5,638-image v6 held-out test split at
640 px. The v4 numbers are a contaminated historical reference because its
training set previously contained exact duplicates and/or augmented relatives
of some test images; they are not a clean clinical benchmark.

| Metric | v4 reference | v6 clean candidate | Delta |
|---|---:|---:|---:|
| mAP50-95 | 0.5214 | 0.4410 | -0.0804 |
| sensitivity at specificity >= 0.90 | 0.9687 | 0.9169 | -0.0518 |
| specificity at selected point | 0.9115 | 0.9027 | -0.0088 |
| normal false positives/image | 0.1201 | 0.1134 | -0.0067 |
| box F2 at IoU 0.50 | 0.8497 | 0.7879 | -0.0618 |

The small false-positive improvement does not compensate for the sensitivity
and localization regression. It fails the predefined no-regression and
>=2-percentage-point sensitivity-improvement gates, so the registry was not
changed.

Next safe route: train a new clean candidate from a stronger architecture or
data/label correction, then compare on an uncontaminated patient/study-grouped
external set. Do not tune repeatedly against this held-out test set.
