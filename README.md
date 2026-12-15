# MedAI

## ## Model benchmarks

MedAI is a deep-learning research system for 2D medical image analysis. It uses image preprocessing to prepare inputs, YOLO to localize findings with bounding boxes, and ResNet18 to classify brain MRI slices. Heatmaps highlight regions that contribute to model predictions. Pixel-level segmentation to delineate lesions remains a research direction.

| Task | External benchmark result |
|---|---|
| **Brain classifier V2** | On BRISC, accuracy was **97.30% vs. 99.20%** for EfficientNet-B0, a gap of **1.90 percentage points**. On BVH, accuracy was **25.43% vs. 28.64%** for the external ResNet50. |
| **Brain detector V3s** | On the 860 tumor-positive BRISC slices, box mAP50–95 was **38.98% vs. 72.30%** for Bezier-YOLO-l, a gap of **33.32 points**. |
| **Anatomy V10 and Wrist V4** | On GRAZPEDWRI-DX, they led YOLOv10-L by **6.92 and 8.94 points** in mAP50 and trailed by **8.54 and 5.82 points** in mAP50–95, respectively. The cohort includes images matching Wrist V4 training files. |
| **Anatomy V10 on FracAtlas** | It led the external YOLO11s by **8.21 points** in mAP50–95 on the 77 images held out by both projects. Nine of those images depict fractures. |

The BRISC cohort overlaps with local brain training files. The full report documents the comparator, test cohort, metrics, and limitations for each evaluated model. [External model benchmark (English and Thai)](docs/benchmarks/20261214/) · [Model weights](release/models/) · [Model registry](shared/MODEL_REGISTRY.json)

MedAI plans to reconstruct patient-specific bones and fracture fragments in 3D, measure fracture geometry in millimeters, display the model in augmented reality, and export it for 3D printing. [3D fracture reconstruction roadmap](docs/design/FRACTURE_3D_ROADMAP.md)

### ผลประเมินโมเดล

MedAI เป็นระบบวิจัยที่ใช้ deep learning เพื่อวิเคราะห์ภาพทางการแพทย์สองมิติ มีการเตรียมภาพก่อนประมวลผล ใช้ YOLO ตรวจตำแหน่งด้วยกรอบ และใช้ ResNet18 จำแนกภาพ MRI สมอง ส่วน heatmap แสดงบริเวณที่มีอิทธิพลต่อคำทำนาย การทำ segmentation เพื่อระบุขอบเขตรอยโรคระดับพิกเซลเป็นแนวทางวิจัยเพิ่มเติม

| งาน | ผลเทียบกับโมเดลภายนอก |
|---|---|
| **Brain classifier V2** | บน BRISC ได้ accuracy **97.30% เทียบกับ 99.20%** ของ EfficientNet-B0 ตาม **1.90 จุดเปอร์เซ็นต์** บน BVH ได้ **25.43% เทียบกับ 28.64%** ของ ResNet50 ภายนอก |
| **Brain detector V3s** | บน BRISC ที่พบเนื้องอก 860 ภาพ ได้ box mAP50–95 **38.98% เทียบกับ 72.30%** ของ Bezier-YOLO-l ตาม **33.32 จุด** |
| **Anatomy V10 และ Wrist V4** | บน GRAZPEDWRI-DX ทั้งคู่นำ YOLOv10-L ที่ mAP50 อยู่ **6.92 และ 8.94 จุด** และตามใน mAP50–95 อยู่ **8.54 และ 5.82 จุด** ตามลำดับ ชุดนี้มีภาพตรงกับไฟล์ฝึกของ Wrist V4 |
| **Anatomy V10 บน FracAtlas** | นำ YOLO11s ภายนอก **8.21 จุด** ใน mAP50–95 บน 77 ภาพที่ทั้งสองโครงการกันไว้ทดสอบ ในจำนวนนี้มีภาพกระดูกหัก 9 ภาพ |

BRISC มีภาพตรงกับไฟล์ฝึกในเครื่องของโมเดลสมอง รายงานฉบับเต็มระบุคู่เทียบ ชุดทดสอบ ตัวชี้วัด และข้อจำกัดของแต่ละโมเดล [รายงานผลประเมินสองภาษา](docs/benchmarks/20261214/#ฉบับภาษาไทย)

MedAI วางแผนสร้างแบบจำลองกระดูกและชิ้นกระดูกหักสามมิติเฉพาะราย วัดขนาดรอยหักเป็นมิลลิเมตร แสดงแบบจำลองใน AR และส่งออกสำหรับพิมพ์สามมิติ [แผนพัฒนาสามมิติ](docs/design/FRACTURE_3D_ROADMAP.md#ฉบับภาษาไทย)

Primary Workflow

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
