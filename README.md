# MedAI

## Model benchmarks

MedAI is a deep-learning system for 2D medical image analysis in research. It combines medical image preprocessing, bounding-box detection of findings on brain MRI and musculoskeletal radiographs, and brain MRI slice classification. The benchmarked models produce bounding boxes or class predictions. Selected workflows also provide heatmaps for review. Pixel-level segmentation is a separate research direction.

[External model benchmark (English and Thai)](docs/benchmarks/20261214/) documents the protocols, results, and limitations for six checkpoints. [Model weights](release/models/) · [Model registry](shared/MODEL_REGISTRY.json)

**ภาษาไทย** MedAI เป็นระบบวิจัยที่ใช้การเรียนรู้เชิงลึกเพื่อวิเคราะห์ภาพทางการแพทย์สองมิติ โดยเตรียมภาพก่อนประมวลผล ตรวจจับตำแหน่งสิ่งที่พบใน MRI สมองและภาพรังสีระบบกระดูกและกล้ามเนื้อด้วยกรอบ และจำแนกประเภทภาพ MRI สมองรายภาพ บางขั้นตอนแสดง heatmap เพื่อช่วยทบทวนผล ส่วนการแบ่งขอบเขตระดับพิกเซลเป็นแนวทางวิจัยเพิ่มเติม

## Primary Workflow

brain/ is now the primary folder for brain imaging work.

Priority order:
1. Brain localization / detection first
2. Brain classification second
3. Optional explainability and review support after prediction quality is stable

Use brain/ when you want the most current and most reliable brain workflow.

## Folder Roles

### brain/
Current main path for brain MRI and brain lesion work.

Use this folder for:
- detector training
- detector inference
- review-needed workflow
- explainability experiments tied to the newer brain detector

### tumor/
Legacy compatibility path.

Keep this folder only for:
- older Medical 5 experiments
- backward compatibility
- reference scripts that should not be treated as the main brain workflow

New work should prefer brain/.

### wrist/
Wrist fracture workflow.

### dashboard/
Local-only Brain/Wrist/Anatomy web and Windows review app. Start the web version:

```powershell
.\dashboard\run_dashboard.ps1
```

Then use `http://127.0.0.1:8765`. Use pseudonymous case references only.
It accepts DICOM, TIFF, JPG, PNG, BMP, and WebP and normalizes them to
metadata-free PNG before inference.

Build the Windows executable:

```powershell
.\dashboard\build_app.ps1
```

The result is `release/MedAI.exe`; it uses the governed models and ML runtime
from this checkout rather than duplicating model weights inside the launcher.

### chiron/
Safety-bounded medicine-ward checklist and handover prototype. It does not
prescribe, calculate doses, or authorize care.

### anatomy/
Governed expansion to other body regions. FracAtlas v8 is available through an
experimental inference, QA, review-pack, feedback, and metrics workflow, but it
remains in `candidate_models` rather than `active_models` because it failed
promotion gates. See `anatomy/CURRENT_STAGE.md`.

## Brain Roadmap

Near-term direction:
1. Make localization reliable
2. Reduce false negatives without flooding reviewers
3. Tune review-needed rules using real cases
4. Add classification as stage 2 only after localization is stable

## Practical Rule

If you are not sure where to start for brain work, start here:
- brain\\run_brain_assistant_upgraded.ps1
- brain\\run_train_brain_detector_gpu.ps1


## Capabilities and Stage

See MEDAI_CAPABILITIES_AND_STAGE.md for current capability level, stage, roadmap, and safety warnings.

Refresh the machine-checked cross-module status:

```powershell
python tools\audit_medai_capabilities.py
```

The generated `MEDAI_CAPABILITY_AUDIT.md` reports tooling separately from
clinical evidence.

Run the complete non-training verification suite:

```powershell
.\run_medai_checks.ps1
```

This runs shared, Brain, Wrist, Anatomy, CHIRON, and Dashboard regression
tests, the governed smoke preflight, and a fresh capability audit. It does not
train or promote models.

Design authority and release gates are indexed in `docs/design/README.md`.
Dataset licenses, citations, and access restrictions are in
`datasets/registry/body_part_datasets.json`.

The current end-of-Year-3 execution target, parallel agent work paths, and
controlled shadow-pilot gates are defined in
`docs/design/YEAR3_CONTROLLED_PILOT_ROADMAP.md`.
