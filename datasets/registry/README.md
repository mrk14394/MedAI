# Dataset provenance and license gate

`body_part_datasets.json` is the access and label-semantics gate for candidate
datasets. `xray_sources.json` preserves the broader set of dataset pages, papers,
leaderboards, code repositories, mirrors, and citations reviewed for X-ray work.
A free download is not enough: the exact version, official source, license or
DUA, citation, label meaning, and split constraints must be preserved.

Status meanings:

- `approved_for_intake`: terms are explicit and compatible with research intake;
- `terms_review_required`: do not download or train until the exact terms are archived;
- `manual_credential_required`: a human must complete the provider's access process;
- `rejected`: incompatible, untraceable, or unsafe for the intended use.

FracAtlas v7 and GRAZPEDWRI-DX are approved for automated research intake.
GRAZPEDWRI-DX remains pediatric-wrist-specific and must use a patient-level
split. MURA must not be treated as fracture-localization ground truth: its
labels indicate study-level normal/abnormal. CheXpert is a chest dataset rather
than a multi-region Anatomy dataset. VinDr-CXR, MIMIC-CXR, MIMIC-CXR-JPG, and
REFLACX must not be scraped or downloaded around credential or DUA controls.

Run a local, read-only artifact audit before extraction:

```powershell
python tools/audit_xray_dataset_intake.py `
  --registry datasets/registry/xray_sources.json `
  --output-dir datasets/raw/intake_audit_YYYYMMDD `
  C:\path\to\dataset.csv C:\path\to\archive.zip
```

The audit computes SHA-256, summarizes CSV schemas, checks ZIP paths and
collisions without extraction, and inspects notebook metadata without executing
notebook cells. Its output directory belongs under ignored raw data storage.

Before training, create a dataset card recording:

1. downloaded file list, byte sizes, and SHA-256;
2. dataset version and retrieval date;
3. frozen license text or provider terms;
4. published citation;
5. patient/study grouping fields and leakage audit;
6. label mapping without semantic broadening;
7. demographic/site/device limitations;
8. clinician review and excluded cases.
