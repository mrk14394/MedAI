# MedAI Dataset Intake Inventory

Date: 2026-05-19

Purpose:
This document records new datasets found for MedAI and ranks them by usefulness for the current roadmap.
No ZIP files were extracted during this audit.

## Current MedAI Need

MedAI is currently at Stage 3.2 for the brain workflow:

- Local inference works.
- Test runner works.
- Clinical review pack works.
- Expert ground truth is still missing.

Dataset priority now:

1. Clean brain datasets with positive/negative cases.
2. Bone/fracture datasets with detection labels.
3. DICOM datasets for future Stage 5 support.
4. Classification-only datasets for stage-2 classifier support.
5. Tabular/non-imaging datasets are low priority.

---

## Source Links Checked

### openmedlab/Awesome-Medical-Dataset

Source:
https://github.com/openmedlab/Awesome-Medical-Dataset

Usefulness:
Good reference index for finding medical datasets.

### FracturedBoneDetection.md

Source:
https://github.com/openmedlab/Awesome-Medical-Dataset/blob/main/resources/FracturedBoneDetection.md

Notes from source:

- CT modality
- 24 CT scans
- 5,567 2D slices
- DICOM format
- Slice-level fracture classification
- Upper and lower limb bones

MedAI fit:

Useful later for DICOM/CT fracture classification research.
Not a direct replacement for wrist X-ray detection because it is CT and slice-level classification.

Priority:
Medium for Stage 5 DICOM/CT expansion.
Low for immediate wrist X-ray localization.

---

## Local Dataset Files Found

### 1. Epic and CSCR hospital Dataset.zip

Path:
`C:/Users/USER/Downloads/Epic and CSCR hospital Dataset.zip`

Size:
241.37 MB

Detected structure:

```text
Epic and CSCR hospital Dataset/Train/glioma: 3018
Epic and CSCR hospital Dataset/Train/pituitary: 2504
Epic and CSCR hospital Dataset/Train/meningioma: 2183
Epic and CSCR hospital Dataset/Train/notumor: 1945
Epic and CSCR hospital Dataset/Test/glioma: 755
Epic and CSCR hospital Dataset/Test/pituitary: 626
Epic and CSCR hospital Dataset/Test/meningioma: 546
Epic and CSCR hospital Dataset/Test/notumor: 487
```

Task type:
Brain MRI classification.

Strengths:

- Train/Test split exists.
- Has no-tumor class.
- Useful for stage-2 classifier.
- Useful for negative cases and subtype support.

Limitations:

- Likely classification-only.
- No bounding boxes or segmentation masks found from ZIP listing.
- May not directly improve detector localization unless converted into weak labels or used as classifier support.

Priority:
High for brain classifier / stage-2 support.
Medium for brain detector.

Recommended action:
Extract to D drive dataset staging, audit sample images, then build a classifier training config.

---

### 2. archive ที่เท่าไหร่ ลืมละ.zip

Path:
`C:/Users/USER/Downloads/archive ที่เท่าไหร่ ลืมละ.zip`

Size:
187.69 MB

Detected structure:

- 4,479 image files
- Classes/folders include tumor types and MRI sequence names such as Astrocitoma T1, Oligodendroglioma T1C+

Task type:
Brain tumor classification / subtype classification.

Strengths:

- Multiple tumor subtype folders.
- Could support future subtype classifier.

Limitations:

- Many files look like web gallery/screenshot style names.
- No box/mask labels found.
- Needs image quality audit before training.

Priority:
Medium.

Recommended action:
Do not train immediately. First run image quality audit and duplicate/screenshot check.

---

### 3. GC_manifest_Brain-Tumor-Progression_20260326.csv

Path:
`C:/Users/USER/Downloads/GC_manifest_Brain-Tumor-Progression_20260326.csv`

Size:
0.09 MB

Detected structure:

- Manifest rows for Brain-Tumor-Progression
- File Type: DICOM
- Image Modality: MR
- Participant IDs such as PGBM-017, PGBM-006

Task type:
DICOM MR dataset manifest.

Strengths:

- Highly relevant for future DICOM support.
- More realistic than JPG screenshot datasets.
- Useful for Stage 5 roadmap.

Limitations:

- Manifest only, not image data itself.
- Needs TCIA/GDC data retrieval workflow.
- Labels/ground truth still need investigation.

Priority:
High for future DICOM pipeline.
Medium for immediate training.

Recommended action:
Keep. Use later when implementing DICOM loader/anonymization/metadata workflow.

---

### 4. TCIA_Data_Retriever_windows_amd64.zip

Path:
`C:/Users/USER/Downloads/TCIA_Data_Retriever_windows_amd64.zip`

Size:
94.71 MB

Detected structure:

- Contains TCIA_Data_Retriever.exe

Task type:
Tool, not dataset.

Strengths:

- May help retrieve DICOM imaging collections.

Limitations:

- Not useful for training by itself.
- Running it may require network and storage planning.

Priority:
Medium for future DICOM work.

Recommended action:
Do not run until we decide where DICOM data will be stored, preferably on D drive.

---

### 5. Bone fracture dataset.zip

Path:
`C:/Users/USER/Downloads/Bone fracture dataset.zip`

Size:
172.51 MB

Detected structure:

```text
BoneFractureDataset/training/fractured: 4480
BoneFractureDataset/training/not_fractured: 4383
BoneFractureDataset/testing/fractured: 360
BoneFractureDataset/testing/not_fractured: 240
```

Task type:
Bone fracture classification.

Strengths:

- Has positive and negative classes.
- Train/test split exists.
- Good for binary fracture classifier.

Limitations:

- No bounding box labels found.
- Likely not wrist-specific.
- Many files may be augmented/rotated.

Priority:
High for bone classifier.
Medium for wrist detector.

Recommended action:
Use later as stage-2 fracture classifier or negative/positive screening model.

---

### 6. Bone fracture dataset Timur fibula.zip

Path:
`C:/Users/USER/Downloads/Bone fracture dataset Timur fibula.zip`

Size:
318.79 MB

Detected structure:

```text
Bone fracture dataset/Bone fracture dataset/Dataset/fracture: 2127 png files
bone.txt: 1
```

Task type:
Likely fracture classification, possibly single-class positive dataset.

Strengths:

- Contains many fracture images.
- Could be useful for positive fracture examples.

Limitations:

- Need to inspect whether non-fracture class exists.
- No obvious labels/masks from ZIP listing.
- Anatomy appears fibula-focused, not wrist.

Priority:
Medium-low for wrist.
Medium for general fracture classifier.

Recommended action:
Audit before use. Do not mix directly with wrist X-ray without labeling anatomy.

---

### 7. Human Bone Fractures Image Dataset (HBFMID).zip

Path:
`C:/Users/USER/Downloads/Human Bone Fractures Image Dataset (HBFMID).zip`

Size:
38.12 MB

Detected structure:

```text
Bone Fractures Detection/data.yaml
Bone Fractures Detection/train/images + labels
Bone Fractures Detection/valid/images + labels
Bone Fractures Detection/test/images + labels
```

Task type:
Bone fracture detection, YOLO-style.

Strengths:

- Has images and TXT labels.
- Has data.yaml.
- Ready for YOLO training.
- Best immediate fit for localization/detection workflow.

Limitations:

- Need inspect classes and image quality.
- Need confirm anatomy distribution.
- May include Roboflow export naming and augmentations.

Priority:
Very high for bone/wrist detection experiments.

Recommended action:
Extract first into D drive staging and audit `data.yaml`, class names, image samples, and label quality.

---

### 8. Bone -Fracture.zip

Path:
`C:/Users/USER/Downloads/Bone -Fracture.zip`

Size:
2005.13 MB

Detected structure:

```text
Bone Fracture/Augmented/Comminuted Bone Fracture: 7366
Bone Fracture/Augmented/Simple Bone Fracture: 6311
Bone Fracture/Orginal/Simple Bone Fracture: 1211
Bone Fracture/Orginal/Comminuted Bone Fracture: 1173
```

Task type:
Bone fracture type classification.

Strengths:

- Large dataset.
- Has fracture subtype classes.
- Could support fracture subtype classifier.

Limitations:

- Large storage cost.
- Many augmented images.
- No no-fracture class visible from listing.
- No detection labels visible.
- Typo `Orginal` suggests dataset may need cleanup.

Priority:
Medium for subtype classification.
Low for immediate localization.

Recommended action:
Do not extract first. Use after smaller detection/classification datasets are audited.

---

### 9. Dataset for fracture classification localization and segmentation of musculoskeletal radiographs.pdf

Path:
`C:/Users/USER/Downloads/Dataset for fracture classification localization and segmentation of musculoskeletal radiographs.pdf`

Size:
1.91 MB

Task type:
Paper/documentation.

Strengths:

- Potentially very relevant if it describes a dataset with classification, localization, and segmentation labels.

Limitations:

- Needs reading/extraction.
- Not a dataset file itself.

Priority:
High to read before choosing bone dataset strategy.

Recommended action:
Review paper and identify dataset name, license, label format, and download source.

---

### 10. archive (1).zip

Path:
`C:/Users/USER/Downloads/archive (1).zip`

Size:
0.05 MB

Detected structure:

```text
realistic_healthcare_dataset.csv
```

Task type:
Tabular healthcare dataset, not imaging.

Strengths:

- Could be useful for unrelated admin/claims workflow experiments.

Limitations:

- Not useful for MedAI imaging detector/classifier.

Priority:
Low.

Recommended action:
Do not import into brain/wrist imaging pipeline.

---

## Recommended Import Order

### First Priority

1. `Human Bone Fractures Image Dataset (HBFMID).zip`
   - Best for YOLO detection.
   - Directly useful for wrist/bone localization experiments.

2. `Epic and CSCR hospital Dataset.zip`
   - Best for brain classifier support.
   - Has no-tumor class.
   - Good for stage-2 classifier and negative case learning.

### Second Priority

3. `Bone fracture dataset.zip`
   - Useful for binary fracture classifier.

4. `Dataset for fracture classification localization and segmentation of musculoskeletal radiographs.pdf`
   - Read to identify better musculoskeletal dataset source.

5. `GC_manifest_Brain-Tumor-Progression_20260326.csv`
   - Prepare for future DICOM work.

### Later Priority

6. `archive ที่เท่าไหร่ ลืมละ.zip`
   - Brain subtype classification, but needs quality audit.

7. `Bone fracture dataset Timur fibula.zip`
   - Anatomy-specific; audit before use.

8. `Bone -Fracture.zip`
   - Large subtype classification dataset; postpone due to size and no detection labels.

9. `archive (1).zip`
   - Non-imaging tabular data; skip for current MedAI imaging pipeline.

---

## Safe Next Step

Do not extract everything.

Recommended next command path:

1. Create dataset staging folders on D drive.
2. Extract only HBFMID first.
3. Audit `data.yaml`, class names, image/label counts.
4. Add it to wrist/bone experimental training path.
5. Extract Epic/CSCR brain dataset second for classifier support.

Suggested staging root:

```text
D:/MedAI_Datasets/
```

Suggested structure:

```text
D:/MedAI_Datasets/
├── bone_detection_hbfmid/
├── brain_classification_epic_cscr/
├── bone_classification_binary/
├── dicom_manifests/
└── _incoming_archives/
```

---

## Clinical Safety Note

These datasets are not automatically clinically reliable.
Each dataset needs:

- license check
- source check
- label quality audit
- duplicate check
- train/test leakage check
- image quality audit
- expert review before clinical claims

MedAI remains AI-assisted only and must not be used as a final diagnosis system.


---

# Additional Dataset Intake - 2026-05-19 Batch 2

This second batch contains stronger candidates for both brain localization and bone classification.
No ZIP files were extracted during this audit.

## New Files Found

### 11. MRI for Brain tumor with Bounding Boxed.zip

Path:
`C:/Users/USER/Downloads/MRI for Brain tumor with Bounding Boxed.zip`

Size:
132.69 MB

Detected structure:

```text
Train/Glioma/images: 1153
Train/Glioma/labels: 1153
Train/Meningioma/images: 1449
Train/Meningioma/labels: 1449
Train/Pituitary/images: 1424
Train/Pituitary/labels: 1424
Train/No Tumor/images: 711
Train/No Tumor/labels: 711
Val/Glioma/images: 136
Val/Glioma/labels: 136
Val/Meningioma/images: 140
Val/Meningioma/labels: 140
Val/Pituitary/images: 136
Val/Pituitary/labels: 136
Val/No Tumor/images: 100
Val/No Tumor/labels: 100
```

Task type:
Brain tumor detection/localization with bounding-box labels.

Strengths:

- Best current candidate for improving brain localization.
- Has image and label pairs.
- Includes no-tumor cases.
- Has Train/Val split.
- Class-aware labels appear likely: Glioma, Meningioma, Pituitary, No Tumor.

Limitations:

- Need inspect label format before training.
- Need verify whether `No Tumor/labels` are empty YOLO files or contain incorrect boxes.
- Need image quality audit for screenshot/text artifacts.
- Need confirm whether labels are YOLO normalized format.

Priority:
Very high.

Recommended action:
Extract first for brain detector upgrade. Audit labels and build a compatible YOLO data.yaml.

---

### 12. Brain Tumor Dataset.zip

Path:
`C:/Users/USER/Downloads/Brain Tumor Dataset.zip`

Size:
184.18 MB

Detected structure:

```text
2 classes/no
2 classes/yes
4 classes/glioma_tumor
4 classes/meningioma_tumor
4 classes/no_tumor or similar
4 classes/pituitary_tumor
```

Task type:
Brain tumor classification.

Strengths:

- Contains binary and multi-class folder structure.
- Useful for classifier support and negative samples.

Limitations:

- No bounding-box labels found.
- Need duplicate/leakage check because it may contain multiple reorganizations of same images.

Priority:
High for classifier support.
Medium for detector.

Recommended action:
Audit after bounding-box brain dataset.

---

### 13. Brain Tumor Dataset 2.zip

Path:
`C:/Users/USER/Downloads/Brain Tumor Dataset 2.zip`

Size:
100.11 MB

Detected structure:

```text
Brain_Tumor_Dataset/Negative: image files
Brain_Tumor_Dataset/Positive: image files
```

Task type:
Brain tumor binary classification.

Strengths:

- Positive/negative classes are useful.
- Good candidate for no-tumor learning and stage-2 classifier.

Limitations:

- No bounding-box labels found.
- Need verify train/test leakage and image source overlap.

Priority:
High for classifier/negative learning.
Medium for localization.

---

### 14. Xray Bone Fracture+Nofracture.zip

Path:
`C:/Users/USER/Downloads/Xray Bone Fracture+Nofracture.zip`

Size:
56.72 MB

Detected structure:

```text
train/Fractured: 91
train/Non-Fractured: 203
val/Fractured: 19
val/Non-Fractured: 43
test/Fractured: 20
test/Non-Fractured: 44
metadata.csv: 1
```

Task type:
Bone fracture binary classification.

Strengths:

- Small and easy to audit.
- Has train/val/test split.
- Has negative cases.
- Good quick baseline for fracture classifier.

Limitations:

- Small dataset.
- No detection labels found.
- Anatomy distribution needs checking.

Priority:
High for quick classifier baseline.
Medium-low for detector localization.

---

### 15. X-Ray Imaging Dataset for Detecting Fractured vs Non fractured.zip

Path:
`C:/Users/USER/Downloads/X-Ray Imaging Dataset for Detecting Fractured vs Non fractured.zip`

Size:
533.91 MB

Detected structure:

```text
Contains nested ZIP:
X-ray Imaging Dataset for Detecting Fractured vs. Non-Fractured Bones.zip
```

Task type:
Likely fracture vs non-fracture classification.

Strengths:

- Potentially large enough for classifier training.

Limitations:

- ZIP contains nested ZIP.
- Need extract or inspect nested zip separately.
- Label format not yet confirmed.

Priority:
Medium.

Recommended action:
Defer until smaller bone datasets are audited.

---

### 16. Redivis-files-2026-05-19.csv

Path:
`C:/Users/USER/Downloads/Redivis-files-2026-05-19.csv`

Size:
2.76 MB

Detected sample:

```text
MURA-v1.1/train/XR_ELBOW/patient00011/study1_negative/image1.png
MURA-v1.1/train/XR_ELBOW/patient00016/study1_positive/image1.png
```

Task type:
MURA v1.1 file manifest, likely musculoskeletal X-ray abnormality dataset.

Strengths:

- Very relevant for bone X-ray classification.
- Includes anatomical regions such as elbow and likely wrist/hand/finger/shoulder/humerus/forearm.
- Positive/negative study-level labels are encoded in folder names.
- If sourced from Stanford MURA, this is a strong research dataset reference.

Limitations:

- CSV manifest only unless image files are downloaded/available.
- Not bounding-box localization.
- Labels are abnormality-level, not necessarily fracture-specific.

Priority:
High for future bone X-ray classification/abnormality screening.
Medium for fracture-specific detector.

Recommended action:
Keep manifest. Do not import until actual image files are available and license/source is checked.

---

### 17. bone-fracture-multi-region-x-ray.ipynb

Path:
`C:/Users/USER/Downloads/bone-fracture-multi-region-x-ray.ipynb`

Size:
0.91 MB

Detected content:

- Kaggle-style binary classification notebook.
- Uses dataset path `fracture-multi-region-x-ray-data`.
- Loads train/val/test folders.
- Includes image display, class distribution, augmentation examples.

Task type:
Reference notebook, not dataset.

Strengths:

- Useful as a quick reference for bone classifier preprocessing and augmentation.

Limitations:

- Not production-oriented.
- No localization labels.
- Should not be copied directly into MedAI pipeline.

Priority:
Medium as reference only.

---

### 18. A_Modified_VGG19-Based_Framework_for_Accurate_and_.pdf

Path:
`C:/Users/USER/Downloads/A_Modified_VGG19-Based_Framework_for_Accurate_and_.pdf`

Task type:
Research paper.

Likely use:
Brain tumor classification reference.

Priority:
Low-medium. Useful for background, not immediate pipeline work.

---

### 19. cancers-15-04007.pdf

Path:
`C:/Users/USER/Downloads/cancers-15-04007.pdf`

Task type:
Research paper.

Likely use:
Brain tumor / cancer imaging reference.

Priority:
Low-medium until reviewed.

---

### 20. Development_of_an_artificial_intelligence-assisted.pdf

Path:
`C:/Users/USER/Downloads/Development_of_an_artificial_intelligence-assisted.pdf`

Task type:
Research paper.

Likely use:
Medical AI workflow / AI-assisted clinical system reference.

Priority:
Medium for documentation and clinical framing.

---

## Updated Dataset Priority After Batch 2

### Immediate Priority

1. `MRI for Brain tumor with Bounding Boxed.zip`
   - Best current dataset for brain localization improvement.
   - Has images and labels.
   - Has no-tumor cases.

2. `Human Bone Fractures Image Dataset (HBFMID).zip`
   - Best current bone/fracture detection dataset.
   - YOLO-style images/labels/data.yaml.

3. `Epic and CSCR hospital Dataset.zip`
   - Strong brain classifier dataset with glioma/meningioma/pituitary/notumor.

### Near-term Priority

4. `Xray Bone Fracture+Nofracture.zip`
   - Small but clean-looking binary fracture classifier dataset.

5. `Bone fracture dataset.zip`
   - Larger binary fracture classifier dataset.

6. `Brain Tumor Dataset 2.zip`
   - Brain positive/negative classifier support.

7. `Brain Tumor Dataset.zip`
   - Brain binary/multiclass classifier support.

### Future Priority

8. `Redivis-files-2026-05-19.csv`
   - MURA manifest, likely Stanford source.
   - Strong future bone abnormality dataset if actual files are available.

9. `GC_manifest_Brain-Tumor-Progression_20260326.csv`
   - DICOM MR manifest for Stage 5.

10. Research PDFs
   - Useful for background and methodology references.

---

## Recommended Next Extraction Order

Do not extract all datasets at once.

Recommended order:

1. Extract `MRI for Brain tumor with Bounding Boxed.zip` to:
   `D:/MedAI_Datasets/brain_detection_bbox/`

2. Audit:
   - image count
   - label count
   - empty labels in No Tumor
   - label format
   - class mapping
   - image quality

3. Build YOLO `data.yaml` for MedAI brain detector upgrade.

4. Extract `HBFMID.zip` to:
   `D:/MedAI_Datasets/bone_detection_hbfmid/`

5. Audit YOLO labels and class names.

6. Only after that, import classification datasets.


---

# Additional Dataset Intake - 2026-05-19 Batch 3

This batch adds normal brain MRI data and references for DICOM, segmentation, and MRI template work.
No ZIP files were extracted during this audit.

## Source Link Checked

### m-aryayi/Medical-Imaging-Datasets

Source:
https://github.com/m-aryayi/Medical-Imaging-Datasets

Usefulness:

A broad public medical imaging dataset index. It includes brain, musculoskeletal, chest, abdomen, and other categories.
This is useful as a dataset discovery map rather than a direct dataset.

MedAI fit:

- Good for finding future brain segmentation datasets.
- Good for finding DICOM datasets.
- Good for finding musculoskeletal datasets beyond Kaggle.

Priority:
Medium-high as a reference index.

---

## New Files Found

### 21. Normal Brain MRI Dataset.zip

Path:
`C:/Users/USER/Downloads/Normal Brain MRI Dataset.zip`

Size:
72.76 MB

Detected structure:

```text
Brain MRI_4.pdf
DICOMDIR
275 .dcm files
275 .jpg files
1 .csv file
```

Example paths:

```text
ST000001/SE000001/IM000001.dcm
ST000001/SE000001/IM000001.jpg
ST000001/SE000002/IM000001.dcm
ST000001/SE000002/IM000001.jpg
```

Task type:
Normal brain MRI / DICOM reference dataset.

Strengths:

- Contains real DICOM files.
- Contains JPG counterparts.
- Very useful for DICOM loader testing.
- Useful as normal/no-tumor reference material.
- Helps Stage 5 DICOM support.

Limitations:

- Appears to be a small normal dataset.
- May represent limited subjects/scanners/sequences.
- Not enough by itself for broad negative clinical validation.
- No tumor labels because it is normal brain data.

Priority:
Very high for DICOM workflow.
High for negative/normal reference.
Medium for detector training.

Recommended action:
Extract later to:
`D:/MedAI_Datasets/brain_normal_dicom/`

Use first for:

- DICOM loading test
- DICOM-to-JPG conversion test
- metadata extraction
- anonymization workflow
- normal reference audit

---

### 22. DICOM datasets for reproducible neuroimaging research across manufacturers and software versions.pdf

Path:
`C:/Users/USER/Downloads/DICOM datasets for reproducible neuroimaging research across manufacturers and software versions.pdf`

Size:
1.20 MB

Task type:
DICOM/neuroimaging reproducibility paper.

MedAI fit:

Useful for Stage 5 DICOM planning and understanding cross-manufacturer variation.

Priority:
Medium.

Recommended action:
Read when implementing DICOM metadata/windowing/anonymization.

---

### 23. ResSAXU-Net_for_multimodal_brain_tumor_segmentation (reseachgate).pdf

Path:
`C:/Users/USER/Downloads/ResSAXU-Net_for_multimodal_brain_tumor_segmentation (reseachgate).pdf`

Size:
2.52 MB

Task type:
Brain tumor segmentation research paper.

MedAI fit:

Useful for future segmentation roadmap. Not a dataset.

Priority:
Medium for segmentation design.

Recommended action:
Keep as reference. Use later when MedAI moves beyond bounding boxes into mask-based segmentation.

---

### 24. Big Field of View MRI T1w and FLAIR Template - NMRI225 (PubMed).pdf

Path:
`C:/Users/USER/Downloads/Big Field of View MRI T1w and FLAIR Template - NMRI225 (PubMed).pdf`

Size:
1.77 MB

Task type:
MRI template / normal reference paper.

MedAI fit:

Useful for understanding T1w/FLAIR template references and normal anatomy context.

Priority:
Low-medium for current detector work.
Medium for future MRI preprocessing/reference alignment.

---

## Updated Priority After Batch 3

### Highest Immediate Value

1. `MRI for Brain tumor with Bounding Boxed.zip`
   - Best current brain localization dataset.

2. `Human Bone Fractures Image Dataset (HBFMID).zip`
   - Best current bone/fracture detection dataset.

3. `Normal Brain MRI Dataset.zip`
   - Best current DICOM/normal brain reference dataset.

### High Value for Classifier/Negative Learning

4. `Epic and CSCR hospital Dataset.zip`
5. `Brain Tumor Dataset 2.zip`
6. `Brain Tumor Dataset.zip`
7. `Xray Bone Fracture+Nofracture.zip`

### Future Research / Stage 5 Value

8. `GC_manifest_Brain-Tumor-Progression_20260326.csv`
9. `Redivis-files-2026-05-19.csv`
10. DICOM and segmentation papers
11. `m-aryayi/Medical-Imaging-Datasets` as reference index

## Updated Safe Import Plan

1. Extract brain bounding-box dataset first.
2. Audit YOLO labels and no-tumor labels.
3. Extract HBFMID second for bone detection.
4. Extract Normal Brain MRI Dataset third for DICOM loader testing.
5. Keep classification datasets staged but do not mix them into detector training until source overlap is checked.



---

# BraTS2020 Intake - Big Dataset Check

File:
`C:/Users/USER/Downloads/Brain Tumor Segmentation (BraTS2020).zip`

Size:
6.76 GB compressed

Audit result:

This archive is not raw BraTS NIfTI format. It appears to be a preprocessed 2D slice-level H5 version.

Detected structure:

```text
57,195 .h5 files
4 .csv files
BraTS2020_training_data/content/data/volume_XXX_slice_YYY.h5
BraTS20 Training Metadata.csv
meta_data.csv
name_mapping.csv
survival_info.csv
```

Important metadata columns found:

```text
slice_path
target
volume
slice
label0_pxl_cnt
label1_pxl_cnt
label2_pxl_cnt
background_ratio
```

Meaning:

- This is likely easier for 2D segmentation experiments than raw `.nii.gz` BraTS.
- It already has slice-level metadata.
- Tumor-containing slices can be selected using label pixel counts.
- Empty/background-only slices can be filtered out for smoke tests.

Strengths:

- Very high value for brain tumor segmentation roadmap.
- Enables 2D segmentation baseline without full 3D NIfTI processing.
- Metadata supports safe sampling.
- Includes survival/name mapping metadata for future research context.

Limitations:

- Huge file count: 57k+ files.
- Extracted folder may be heavy and slow on Windows.
- H5 format needs reader audit before training.
- Not raw NIfTI, so some BraTS 3D workflows will not directly apply.
- Must not be extracted on C drive.

MedAI fit:

This is an experimental segmentation track dataset, not a replacement for the current detector pipeline.

Recommended status:

**Very high value, handle carefully.**

Recommended storage:

```text
D:/MedAI_Datasets/brats2020_h5_raw/
D:/MedAI_Datasets/brats2020_h5_audit/
D:/MedAI_Datasets/brats2020_h5_sample/
```

Recommended first step:

Do not extract all blindly.

Safe plan:

1. Extract only CSV metadata first if possible.
2. Analyze metadata to select a small sample.
3. Extract a limited number of H5 slices for 1-3 volumes.
4. Inspect H5 keys/shapes.
5. Render sample image/mask overlays.
6. Only then build 2D U-Net baseline.

Machine safety note:

Avoid full 3D U-Net and avoid full dataset export at this stage.
Start with sample slices only.

Roadmap placement:

```text
Stage 5 experimental segmentation branch
```

Possible branch structure:

```text
brain/segmentation_experimental/
??? BRATS2020_NOTES.md
??? scripts/
?   ??? audit_brats2020_h5.py
?   ??? extract_brats2020_metadata.py
?   ??? preview_brats2020_h5.py
?   ??? export_brats2020_sample_slices.py
??? outputs/
```
