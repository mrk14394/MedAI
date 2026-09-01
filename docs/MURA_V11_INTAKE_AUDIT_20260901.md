# Analysis Report: MURA v1.1 archive intake

**Date:** 2026-09-01

**Skill used:** `bio-orchestrator`

**Input:** `MURA.zip` (attachment-backed local archive)

## Methods

The archive was examined read-only with Python 3.12.13 and
`tools/audit_xray_dataset_intake.py`. SHA-256 was streamed in 8 MiB chunks.
The ZIP central directory was read without extracting image pixels. Checks
included entry counts, file extensions, encryption flags, absolute/parent-path
entries, case-insensitive collisions, and expected metadata filenames.

Auditor SHA-256:
`3a202c6b9a25259137d7df05f07e460e01b23ead7945b86d314805e1507a9d6a`.

## Results

| Check | Result |
|---|---:|
| Archive bytes | 3,374,985,543 |
| Archive SHA-256 | `d95a96e1e8a4d035ae8f326d1e7498ff69fefa15c1bb072521cf596d542f2588` |
| ZIP entries/files | 40,013 / 40,013 |
| PNG images | 40,009 |
| CSV files | 4 |
| Uncompressed payload | 3.140 GiB |
| Compressed payload | 3.134 GiB |
| Encrypted entries | 0 |
| Unsafe paths | 0 |
| Case-insensitive collisions | 0 |
| Extraction performed | No |

Metadata entries found:

- `MURA-v1.1/train_image_paths.csv`
- `MURA-v1.1/train_labeled_studies.csv`
- `MURA-v1.1/valid_image_paths.csv`
- `MURA-v1.1/valid_labeled_studies.csv`

The archive root and file layout identify it as MURA v1.1 public train/valid
data rather than the previously supplied repository-sized code archive. The
published 40,561-image total includes the competition's hidden test material;
the supplied archive exposes public train/valid assets and should not be
represented as containing the hidden test set.

## Limitations and decision

The attachment-backed Downloads path was withdrawn after the first complete
audit. A second pass over CSV contents for exact patient/study counts, path
referential integrity, and train/validation patient overlap therefore remains
pending. No clinical-training or promotion claim is made from this structural
audit.

The archive passed structural safety checks, but the registry status remains
`terms_review_required`. Stanford AIMI terms must be archived in the dataset
card before extraction or training. MURA labels remain study-level
normal/abnormal and must not be treated as fracture boxes.

## Reproducibility

```powershell
python tools/audit_xray_dataset_intake.py `
  --registry datasets/registry/xray_sources.json `
  --output-dir datasets/raw/xray_intake_20260901/audit_mura_v11_20260901 `
  C:\path\to\MURA.zip
```

Expected archive SHA-256:
`d95a96e1e8a4d035ae8f326d1e7498ff69fefa15c1bb072521cf596d542f2588`.

## References

- Stanford AIMI MURA catalog: https://aimi.stanford.edu/datasets/mura-msk-xrays
- Dataset DOI: https://doi.org/10.71718/cwh3-0p32
- Competition and collection details: https://stanfordmlgroup.github.io/competitions/mura/
- Rajpurkar P, Irvin J, Bagul A, et al. MURA: Large Dataset for Abnormality
  Detection in Musculoskeletal Radiographs. arXiv:1712.06957.
