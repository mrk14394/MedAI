# X-ray dataset intake and development map — 2026-09-01

## Outcome

The supplied material is useful, but it represents three different product
tracks. It must not be merged into one label space:

1. **MedAI Anatomy / musculoskeletal** — FracAtlas, MURA, and GRAZPEDWRI-DX.
2. **MedAI Chest** — CheXpert, CheXpert Plus, NIH ChestX-ray14, VinDr-CXR,
   MIMIC-CXR, MIMIC-CXR-JPG, and REFLACX.
3. **Report safety and evaluation** — RadEvalX, ReXErr-v1, and the derived
   cardiomegaly biomarker tables.

`Anatomy-XNet` is the name of a chest-classification paper. It does not refer
to MedAI's multi-region musculoskeletal Anatomy module.

## Local artifact inventory

The following sizes were observed during the intake. `MURA.zip` was available
long enough to complete a SHA-256 and ZIP central-directory audit. Other
attachment-backed files were no longer visible from the local shell at final
audit time, so their SHA-256 and archive contents remain pending. Do not assume
a ZIP is complete from its filename.

| Artifact | Observed bytes | Interpretation | Current intake status |
|---|---:|---|---|
| `CheXpert-v1.0-small.zip` | 11,496,130,509 | likely the downsampled CheXpert image dataset | Large local archive; central-directory and SHA-256 audit pending |
| `dataset.csv` | 1,850,724 | user identified this as GRAZPEDWRI-DX metadata | Metadata candidate; schema and patient IDs not yet verified |
| `folder_structure.zip` | 26,304,897 | user identified this as GRAZPEDWRI-DX structure/annotations | Annotation structure candidate; ZIP audit pending |
| `images_part1` … `images_part4` | not observed | GRAZPEDWRI-DX image archives | **Missing**; Anatomy cannot train on GRAZ images yet |
| `mura-classification-baseline.ipynb` | 67,878 | third-party notebook | Reference only; never execute before code review |
| `Mura-Stanford-Bone-Xray-abnormalities-detection-master.zip` | 4,322,406 | repository-sized archive, not the 40,561-image MURA dataset | Code only until proven otherwise |
| `MURA.zip` | 3,374,985,543 | MURA v1.1 public train/valid archive | SHA-256 and safe central-directory audit passed; patient/study cross-check pending |
| `vindr-cxr-main.zip` | 7,590 | repository-sized archive | Support code only; not VinDr-CXR DICOM data |
| `chexpert_plus.apa` | 105 | citation export | Reference metadata, not image/report data |
| `CheXNet_Radiologist-Level_Pneumonia_Detection_on_C.pdf` | 566,172 | paper | Reference |
| `MURA_Dataset_Towards_Radiologist-Level_Abnormality.pdf` | 445,900 | paper | Reference |
| `Deep_learning_for_chest_radiograph_diagnosis_A_ret.pdf` | 2,236,997 | paper/review | Reference |
| `arXivPreprint.pdf` | 499,745 | ambiguous filename | Resolve title/DOI from PDF metadata after re-attach |
| `Trustworthy deep learning framework for the detection of abnormalities in X-ray shoulder images.pdf` | 7,296,254 | paper | Reference for MURA/shoulder methods |
| `s41597-022-01498-w.pdf` | 1,534,477 | VinDr-CXR data descriptor | Reference |

Verified `MURA.zip` SHA-256:
`d95a96e1e8a4d035ae8f326d1e7498ff69fefa15c1bb072521cf596d542f2588`.
The archive contains 40,013 files: 40,009 PNG images and the four official
train/valid image-path and labeled-study CSV files under `MURA-v1.1/`. No
encrypted entries, unsafe ZIP paths, or case-insensitive filename collisions
were found. The archive was not extracted.

The raw files and extracted datasets are ignored by Git. Git stores only
registries, checksums, audit reports, citations, code, and reproducibility
manifests.

## Development priority

### 1. Push MedAI Anatomy first

**GRAZPEDWRI-DX** is the strongest immediate addition for fracture localization:
20,327 pediatric wrist radiographs from 6,091 patients, with fracture boxes and
other object annotations. It is public under CC BY 4.0. Use a patient-level
split, keep 16-bit source PNGs immutable, and record any 8-bit conversion in the
run manifest. Do not reproduce the paper's random image split because it can
leak the same patient across splits.

**MURA** adds seven upper-extremity regions and study-level normal/abnormal
labels. It should train a body-region/input guard and an abnormality head, not a
fracture detector. It has 40,561 images from 14,863 studies and 12,173 patients;
predictions and splits must remain patient/study-aware.

**FracAtlas** remains the multi-region fracture-localization base. GRAZ should
be trained and evaluated as a separate pediatric wrist candidate before any
carefully mapped joint experiment. MURA should remain a separate task head.

Promotion order:

1. restore and audit GRAZ metadata, structure, and all four image parts;
2. build a patient-level GRAZ split and conversion manifest;
3. train a GRAZ-only wrist detector and evaluate by patient, view, age, and sex;
4. obtain actual MURA images under Stanford terms;
5. train MURA region/abnormality heads with study aggregation;
6. test an ensemble or routing architecture only after each source has an
   independent frozen test result;
7. keep Anatomy experimental until clinician review and cross-site validation
   pass the promotion gates.

### 2. Create a separate Chest module

CheXpert, CheXpert Plus, NIH ChestX-ray14, VinDr-CXR, MIMIC-CXR/JPG, and
REFLACX are high-value chest resources, but feeding them into MedAI Anatomy
would teach the wrong domain. The historical CheXpert leaderboard's top entry
is the Deep AUC Maximization ensemble (AUC 0.930); the leaderboard is historical
and closed, so it is a method reference rather than a current production claim.

Recommended chest sequence:

1. audit the local CheXpert-small ZIP without extraction;
2. establish a patient-level chest classifier with explicit uncertainty-label
   policy and frontal/lateral handling;
3. use NIH ChestX-ray14 only for external pretraining/evaluation after official
   terms and duplicate checks;
4. use VinDr-CXR for radiologist-box localization after the human credential,
   CITI training, and DUA steps are complete;
5. add MIMIC-CXR/JPG and REFLACX only under their own authorized access and
   without redistributing identifiers or derived restricted artifacts.

## Access and license gates

| Resource | Access decision | Permitted role now |
|---|---|---|
| FracAtlas v7 | CC BY 4.0; approved | Anatomy training |
| GRAZPEDWRI-DX | CC BY 4.0; approved | Anatomy training after complete-file audit |
| MURA / CheXpert / CheXpert Plus | Stanford AIMI research-use terms; commercial use separately licensed | Research intake only after exact terms are archived |
| VinDr-CXR | PhysioNet credential, CITI training, signed DUA | Manual access only |
| MIMIC-CXR / MIMIC-CXR-JPG | PhysioNet credential, CITI training, signed DUA | Manual access only |
| REFLACX | Registered user and Restricted Health Data DUA; MIMIC images separately required | Manual access only |
| RadEvalX | CC BY-NC-SA 4.0 | Non-commercial report evaluation |
| ReXErr-v1 | ODC Attribution 1.0 | Report-error research with attribution |
| CXR cardiomegaly biomarkers | ODC Attribution 1.0 | Derived-biomarker evaluation |
| NIH ChestX-ray14 | public archive; archive official terms before use | Pending terms audit |

No automation may accept a DUA, reuse another person's credentials, bypass a
provider gate, or publish restricted raw data. The Restricted Health Data Use
Agreement also prohibits re-identification and sharing access.

## Citation chains to preserve

Every trained model card must cite the dataset page, persistent identifier,
original data paper, and platform citation where applicable. At minimum:

- **GRAZPEDWRI-DX:** [Figshare dataset](https://figshare.com/articles/dataset/GRAZPEDWRI-DX/14825193),
  [dataset DOI](https://doi.org/10.6084/m9.figshare.14825193), and
  [Scientific Data paper](https://doi.org/10.1038/s41597-022-01328-z).
- **MURA:** [Stanford AIMI catalog](https://aimi.stanford.edu/datasets/mura-msk-xrays),
  [dataset DOI](https://doi.org/10.71718/cwh3-0p32),
  [competition page](https://stanfordmlgroup.github.io/competitions/mura/), and
  [paper](https://arxiv.org/abs/1712.06957).
- **CheXpert:** [AIMI catalog](https://aimi.stanford.edu/datasets/chexpert-chest-x-rays),
  [dataset DOI](https://doi.org/10.71718/y7pj-4v93),
  [competition page](https://stanfordmlgroup.github.io/competitions/chexpert/),
  and [paper](https://arxiv.org/abs/1901.07031).
- **CheXpert Plus:** [AIMI catalog](https://aimi.stanford.edu/datasets/chexpert-plus),
  [dataset DOI](https://doi.org/10.71718/6nvz-pm34), and
  [paper](https://arxiv.org/abs/2405.19538).
- **VinDr-CXR:** [PhysioNet dataset](https://physionet.org/content/vindr-cxr/1.0.0/),
  [dataset DOI](https://doi.org/10.13026/3akn-b287), and
  [Scientific Data paper](https://doi.org/10.1038/s41597-022-01498-w).
- **MIMIC-CXR:** [PhysioNet dataset](https://physionet.org/content/mimic-cxr/2.1.0/),
  [version DOI](https://doi.org/10.13026/4jqj-jw95), and the MIMIC-CXR data paper.
- **MIMIC-CXR-JPG:** [PhysioNet v2.0.0](https://physionet.org/content/mimic-cxr-jpg/2.0.0/),
  [version DOI](https://doi.org/10.13026/8360-t248), and
  [data paper](https://arxiv.org/abs/1901.07042).
- **REFLACX:** [PhysioNet dataset](https://physionet.org/content/reflacx-xray-localization/1.0.0/),
  [dataset DOI](https://doi.org/10.13026/e0dj-8498), and
  [Scientific Data paper](https://doi.org/10.1038/s41597-022-01441-z), plus its
  MIMIC-CXR and MIMIC-CXR-JPG parent citations.
- **NIH ChestX-ray14:** [official NIH archive](https://nihcc.app.box.com/v/ChestXray-NIHCC),
  [Kaggle mirror](https://www.kaggle.com/datasets/nih-chest-xrays/data), and
  [CVPR paper](https://doi.org/10.1109/CVPR.2017.369).
- **RadEvalX / ReXErr / cardiomegaly:** retain each PhysioNet version DOI and
  the parent dataset citations listed on its resource page.

The complete link and method index is machine-readable in
`datasets/registry/xray_sources.json`.

## Governed training-run layout

New runs use this structure:

```text
shared/runs/<module>/<task>/<dataset>/<UTC>_<name>/
  config/       requested parameters and trainer arguments
  provenance/   run manifest, dataset version, citations, hashes, runtime
  metrics/      epoch metrics and machine-readable summaries
  figures/      loss curves, PR/ROC curves, calibration, confusion matrices
  checkpoints/  best/last model weights
  logs/         TensorBoard and process logs
  evaluation/   frozen-test, subgroup, and clinician-review results
  trainer/      residual native trainer files and interrupted-run recovery
```

Completed Ultralytics runs are organized automatically. Interrupted runs leave
the native `trainer` directory intact for recovery. Existing run folders are
never overwritten.

## Reproducibility command

After the local files are visible again:

```powershell
python tools/audit_xray_dataset_intake.py `
  --registry datasets/registry/xray_sources.json `
  --output-dir datasets/raw/xray_intake_20260901/audit `
  C:\path\to\CheXpert-v1.0-small.zip `
  C:\path\to\dataset.csv `
  C:\path\to\folder_structure.zip
```

This hashes every file, inspects archive structure without extraction, reports
CSV headers/counts without copying rows, and reads notebook metadata without
executing notebook code.
