# Quick Start Baselines

This folder is the lightweight entry point for MedAI dataset work.

## Goal
Start with the smallest, clearest, most practical datasets before moving to heavier or noisier collections.

## Recommended Order
1. Brain detection baseline
2. Wrist detection baseline
3. Medical5 reference check
4. Brain classification support
5. Move up to `02_SERIOUS_TRAINING` only after smoke tests and output review feel stable

## What To Use First
### Brain Detection
- zipped source: `D:\Medical dataset\01_QUICK_START_BASELINES\MRI for Brain tumor with Bounding Boxed.zip`
- alternate small YOLO source: `D:\Medical dataset\01_QUICK_START_BASELINES\brain tumor detection.v1i.yolov11.zip`
- local active folder shortcut: `local_brain_detection_active`

### Wrist / Fracture Detection
- zipped source: `D:\Medical dataset\01_QUICK_START_BASELINES\Wrist-Junk.v1i.yolov11.zip`
- support dataset: `D:\Medical dataset\01_QUICK_START_BASELINES\Human Bone Fractures Image Dataset (HBFMID).zip`
- local active folder shortcut: `local_wrist_detection_active`

### Cross-Check / Mixed Reference
- zipped source: `D:\Medical dataset\01_QUICK_START_BASELINES\medical 5.v1i.yolov11.zip`
- local reference shortcut: `local_medical5_reference`

### Simple Classification Support
- zipped source: `D:\Medical dataset\01_QUICK_START_BASELINES\Xray Bone Fracture+Nofracture.zip`
- local reference shortcut: `local_brain_classification_reference`

## Rule
Do not jump to advanced segmentation or DICOM-heavy datasets until the quick-start path can:
- train
- run inference
- save outputs
- generate readable review material
- survive simple smoke tests
