# Dataset provenance and license gate

`body_part_datasets.json` is the source of truth for candidate datasets. A free
download is not enough: the exact version, official source, license or DUA,
citation, label meaning, and split constraints must be preserved.

Status meanings:

- `approved_for_intake`: terms are explicit and compatible with research intake;
- `terms_review_required`: do not download or train until the exact terms are archived;
- `manual_credential_required`: a human must complete the provider's access process;
- `rejected`: incompatible, untraceable, or unsafe for the intended use.

Only FracAtlas v7 is currently approved for automated intake. MURA must not be
treated as fracture-localization ground truth: its labels indicate study-level
normal/abnormal. VinDr-CXR must not be scraped or downloaded around PhysioNet's
credential and DUA controls.

Before training, create a dataset card recording:

1. downloaded file list, byte sizes, and SHA-256;
2. dataset version and retrieval date;
3. frozen license text or provider terms;
4. published citation;
5. patient/study grouping fields and leakage audit;
6. label mapping without semantic broadening;
7. demographic/site/device limitations;
8. clinician review and excluded cases.
