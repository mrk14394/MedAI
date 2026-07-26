# MedAI Capabilities & Stage Overview

## Re-frame: MedAI-style AI-assisted Medical Imaging Workflow

MedAI คือระบบ AI-assisted medical imaging prototype ที่ออกแบบมาเพื่อช่วยลดภาระงานของบุคลากรทางการแพทย์ ไม่ใช่ระบบวินิจฉัยแทนแพทย์

ระบบนี้ทำหน้าที่เป็น:

- Local AI assistant สำหรับ medical image review
- Screening / triage support tool
- Explainability-focused imaging workflow
- Case preparation system สำหรับส่งต่อให้แพทย์หรือผู้เชี่ยวชาญตรวจ
- Research prototype สำหรับพัฒนาไปสู่ clinical-grade validation ในอนาคต

แนวคิดหลัก:

```text
Medical Image -> AI-assisted Detection -> Explainability -> Risk / Review Label -> Report -> Human Review
```

MedAI ไม่เคยถูกออกแบบมาเพื่อ replace doctor
MedAI ถูกออกแบบมาเพื่อ assist medical personnel, reduce cognitive workload, organize workflow, และช่วยให้เคสที่ควรตรวจต่อถูกเตรียมอย่างเป็นระบบ

---

## Current System Concept

ตอนนี้ MedAI มีสองสายหลัก:

1. Wrist fracture detection
2. Brain lesion / tumor localization workflow

สายที่กำลังพัฒนาหลักตอนนี้คือ:

**Brain MRI AI-assisted localization workflow**

ระบบปัจจุบันสามารถ:

- รัน local ได้
- ใช้ model ที่ train เองได้
- ไม่ต้องพึ่ง Roboflow API แล้วใน workflow หลัก
- สร้าง annotated image ได้
- สร้าง custom heatmap ได้
- สร้าง report ได้
- เก็บ scan history ได้
- แยกเคสตาม clinical readiness ได้
- สร้าง clinical review pack ให้แพทย์ดูต่อได้

---

## Current Stage

MedAI brain workflow ตอนนี้อยู่ที่:

**Stage 3.4: Expert Feedback Import Ready**

แปลว่า:

ระบบผ่านขั้น local prototype และ test validation เบื้องต้นแล้ว ตอนนี้สามารถเตรียมเคสสำหรับส่งต่อให้แพทย์หรือผู้เชี่ยวชาญ review ได้อย่างเป็นระบบ แต่ยังไม่ใช่ clinical-grade diagnostic system

สถานะปัจจุบัน:

- Stage 1: Local Foundation — complete
- Stage 2: Test Validation / Localization Hardening — mostly complete
- Stage 3.1: Case Selection — complete
- Stage 3.2: Clinical Review Pack — complete
- Stage 3.3: Expert Ground Truth Template — complete
- Stage 3.4: Feedback Import Tooling — complete; awaiting expert-reviewed CSV
- Stage 3.5: Clinical Metrics Report — pending
- Stage 4: Expert Feedback Integration — not started
- Stage 5: Clinical-grade Prototype Readiness — not yet

---

## Stage Roadmap

### Stage 1: Local Foundation

เป้าหมาย:

ทำให้ระบบรัน local ได้และไม่ผูกติดกับ external API

สิ่งที่ทำแล้ว:

- แยก brain workflow ออกจาก tumor legacy workflow
- ย้าย workflow หลักมาใช้ local model
- เตรียม folder structure สำหรับ brain/wrist/shared
- train detector local ได้
- มี script runner ใช้งานง่าย
- ย้าย project ไป drive D โดยยังใช้ Desktop path เดิมผ่าน junction ได้

สถานะ:

**Complete**

ระดับใช้งาน:

เหมาะสำหรับ development, local testing, model training

---

### Stage 2: Test Validation / Localization Hardening

เป้าหมาย:

ทำให้ detector วงตำแหน่งให้เสถียรขึ้น ลด box เพี้ยน ลด false positive และทำให้ debug ง่าย

สิ่งที่ทำแล้ว:

- Brain detector trained locally
- Validation metric จาก training อยู่ระดับดีบน dataset เดียวกัน
- เพิ่ม postprocess filtering
- เพิ่ม Soft-NMS cleanup
- ปรับ confidence threshold แบบ conservative
- ลด label ทับภาพ
- เพิ่ม custom heatmap mode
- เพิ่ม attention stability score
- เพิ่ม test runner
- เพิ่ม test summary
- เพิ่ม test shortlist สำหรับเคสที่ควร tune
- เพิ่ม clinical-friendly label สำหรับแพทย์

ผล test ล่าสุด:

```text
Total cases: 85
TEST_PASS: 0
TEST_REVIEW: 27
TEST_TUNE_REQUIRED: 32
TEST_NO_FINDING_CHECK: 26
```

Doctor-facing readiness:

```text
Ready for clinician review: 0
Clinician review advised; technically usable: 27
Technical tuning recommended before clinical review: 32
No AI-assisted finding; image/context review advised: 26
```

สถานะ:

**Mostly complete, still tunable**

ระดับใช้งาน:

เหมาะสำหรับ research testing, engineering validation, pre-review case organization

ยังไม่เหมาะสำหรับ clinical decision-making

---

### Stage 3: Clinical Review Preparation

เป้าหมาย:

จัดผล AI ให้อยู่ในรูปแบบที่แพทย์หรือผู้เชี่ยวชาญสามารถ review ได้ง่าย ไม่รก และไม่ใช้ศัพท์ที่ทำให้เข้าใจว่า AI ตัดสิน diagnosis เอง

Stage 3 ย่อย:

1. Case Selection
2. Clinical Review Pack Creation
3. Ground Truth Template
4. Feedback Import
5. Clinical Metrics Report

สิ่งที่ทำแล้ว:

- แยกเคสตาม clinical readiness
- สร้าง clinical review pack
- สร้าง clinical review template ให้ผู้เชี่ยวชาญกรอก
- จัด folder ตามกลุ่ม review priority
- เก็บ original image, annotated image, heatmap, raw heatmap, report, summary

Clinical review pack path:

```text
brain/validation/clinical_review_pack
```

โครงสร้าง pack:

```text
clinical_review_pack/
├── README_FOR_CLINICAL_REVIEW.md
├── clinical_review_template.csv
├── cases_by_readiness/
│   ├── 01_ready_for_clinician_review/
│   ├── 02_clinician_review_advised/
│   ├── 03_technical_tuning_recommended/
│   └── 04_no_ai_finding_context_review/
├── reports/
├── summaries/
├── run_logs/
└── test_check/
```

สถานะ:

**Stage 3.4 tooling complete; expert feedback not yet available**

ระดับใช้งาน:

เหมาะสำหรับเตรียมส่งต่อให้แพทย์ review

ยังไม่ใช่ clinical validation เพราะยังไม่มี expert ground truth กลับมา

---

### Stage 4: Expert Feedback Integration

เป้าหมาย:

นำผล review จากแพทย์กลับมาเทียบกับ AI output แล้วจูนระบบอย่างมีหลักฐาน

สิ่งที่ต้องทำต่อ:

- import clinical_review_template.csv ที่แพทย์กรอกกลับมา
- map expert label กลับเข้ากับ filename เดิม
- แยก accepted / rejected / uncertain cases
- วิเคราะห์ false positive
- วิเคราะห์ false negative
- ปรับ threshold จาก expert feedback
- ปรับ anatomical/domain guard
- สร้าง metric report จาก expert-reviewed data

Metric ที่ต้องมี:

- sensitivity / recall
- specificity
- precision
- false negative rate
- false positive rate
- confusion matrix
- ROC-AUC ถ้าข้อมูลพอ
- PR-AUC ถ้าข้อมูลพอ

สถานะ:

**Pending expert feedback**

ระดับใช้งาน:

เริ่มเข้าใกล้ clinical validation research ได้ แต่ยังต้องอยู่ภายใต้ผู้เชี่ยวชาญ

---

### Stage 5: Clinical-grade Prototype Readiness

เป้าหมาย:

ทำให้ระบบพร้อมสำหรับ demo/research deployment แบบจริงจังใน environment ที่ควบคุมได้

สิ่งที่ต้องทำ:

- versioned model registry
- audit log
- reproducible inference config
- ONNX export
- CPU inference optimization
- calibration
- uncertainty estimation
- DICOM support
- privacy/anonymization workflow
- robust report export
- UI ที่อ่านง่าย
- validation documentation
- failure mode documentation

สถานะ:

**Not yet**

ระดับใช้งาน:

เหมาะสำหรับ controlled research demo หลังผ่าน expert validation แล้วเท่านั้น

---

## Current Capabilities

### 1. Local Brain MRI AI-assisted Detection

Input:

- Brain MRI image files
- JPG / PNG / JPEG style inputs ใน workflow ปัจจุบัน

Output:

- annotated image
- AI-assisted finding label
- confidence score
- risk / review label
- report spreadsheet
- scan history folder

Current readiness:

**Works as research prototype**

Limitation:

ยังต้องเพิ่ม DICOM support และ expert validation

---

### 2. Custom Heatmap Explainability

MedAI มี custom heatmap mode ที่ไม่ใช่ Grad-CAM

ใช้เพื่อ:

- ช่วยดูว่า AI focus แถวไหน
- ช่วย debug localization
- ช่วยให้แพทย์เห็น AI attention แบบ visual aid

Output:

- heatmap overlay
- raw heatmap
- attention stability score
- attention compactness / entropy support

Current readiness:

**Usable as explainability aid**

Limitation:

Heatmap ไม่ใช่หลักฐาน diagnosis และอาจ misleading ได้ ต้องใช้ร่วมกับ human review เท่านั้น

---

### 3. Grad-CAM Support

สถานะ Grad-CAM ตอนนี้:

- native Grad-CAM fallback มีแล้ว
- ใช้กับ classifier/stage-2 support ได้
- full pytorch-grad-cam runtime ยังไม่ได้เป็น main path

Current readiness:

**Debug/support tool only**

Limitation:

ยังไม่ควรใช้ Grad-CAM เป็น clinical explanation หลัก จนกว่าจะ validate กับ expert feedback

---

### 4. Stage-2 Classifier Support

ระบบมี classifier support ต่อกับ detector crop แล้ว

ใช้เพื่อ:

- ช่วยสนับสนุน subtype/class suggestion
- ช่วยลด false positive ในอนาคต
- ช่วยสร้าง classifier Grad-CAM

Current readiness:

**Support-only, not primary decision path**

Important:

Detector localization ยังเป็นแกนหลักตอนนี้ Classifier ยังไม่ควรใช้ตัดสินแทน detector หรือแพทย์

---

### 5. Test Runner

Command:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_test.ps1
```

Output:

```text
test_check/test_check_report.csv
test_check/test_tune_shortlist.csv
test_check/test_check_summary.json
```

ใช้เพื่อ:

- ตรวจ non-clinical quality
- แยกเคสที่ควร tune
- แยกเคสที่พร้อมส่ง clinician review
- ใช้ MOA analogy เฉพาะฝั่ง debug
- export clinical readiness wording สำหรับฝั่งแพทย์

Current readiness:

**Usable now**

---

### 6. Clinical Review Pack Builder

Command:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_build_clinical_review_pack.ps1
```

Output:

```text
brain/validation/clinical_review_pack
```

ใช้เพื่อ:

- เตรียมเคสส่งแพทย์
- แยกภาพตาม readiness
- ให้ template สำหรับแพทย์กรอก ground truth
- เก็บ report/heatmap/logs ครบในที่เดียว

Current readiness:

**Usable now for expert review preparation**

---

## Pipeline Overview

```text
[Medical Image Input]
        ↓
[Preprocessing / Resize / Contrast Handling]
        ↓
[Detector Localization]
        ↓
[Postprocess / Soft-NMS / Threshold Filtering]
        ↓
[Anatomical & Domain Guard]
        ↓
[Risk / Review Label]
        ↓
[Heatmap / Explainability]
        ↓
[Report + Scan History]
        ↓
[Run Test]
        ↓
[Clinical Review Pack]
        ↓
[Human Expert Review]
```

---

## Layer 1: Input & Preprocessing

Input streams:

- MRI image file
- future: DICOM
- future: patient/session metadata

งาน:

- load image
- normalize contrast
- optional resize for CPU-friendly inference
- preserve readable output

Current status:

**Basic image input works**

Future:

DICOM windowing, anonymization, metadata extraction

---

## Layer 2: Detection & Localization

Core model:

- YOLO-style local detector

งาน:

- detect suspicious lesion-like region
- output bounding box
- output confidence

Current status:

**Works, but still needs robustness tuning**

Known issue:

- false positives on out-of-distribution images
- possible off-target boxes
- screenshot/non-clean MRI input can confuse model

---

## Layer 3: Postprocessing & Guard Logic

Current modules:

- confidence filtering
- Soft-NMS
- max detections control
- anatomical guard
- domain guard
- single-lesion prior

งาน:

- reduce duplicate detections
- suppress obvious low-confidence clutter
- reduce boxes outside plausible cranial region
- flag unstable/low-confidence cases for review

Current status:

**Active and improving**

---

## Layer 4: Explainability

Modes:

- custom non-GradCAM heatmap
- native Grad-CAM fallback for classifier
- future: full pytorch-grad-cam integration

Outputs:

- heatmap overlay
- raw heatmap
- attention stability score
- attention compactness / entropy

Current status:

**Useful for debug and review support**

Warning:

Heatmap can mislead if treated as proof. It must be interpreted as visual support only

---

## Layer 5: Reporting & Human Workflow

Outputs:

- annotated image
- heatmap image
- raw heatmap
- Excel report
- JSON summary
- scan history
- clinical review pack

Clinical wording:

- AI-assisted finding
- suggested finding
- clinician review advised
- technical tuning recommended
- no AI-assisted finding; image/context review advised

Current status:

**Usable for review preparation**

---

## Folder Structure

Current key structure:

```text
MedAI/
├── brain/
│   ├── scripts/
│   │   ├── brain_local_assistant_upgraded.py
│   │   ├── run_test.py
│   │   ├── build_clinical_review_pack.py
│   │   └── train_brain_detector.py
│   ├── inputs/
│   ├── outputs/
│   ├── validation/
│   │   └── clinical_review_pack/
│   ├── brain_local_assistant_config.json
│   ├── run_test.ps1
│   ├── run_build_clinical_review_pack.ps1
│   ├── CURRENT_STAGE.md
│   └── BRAIN_PROGRESS_BOARD.md
├── wrist/
├── tumor/                 # legacy compatibility
├── shared/
│   ├── medai_extensions/
│   └── runs/
├── datasets/
└── README.md
```

---

## Commands

Run brain assistant:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_brain_assistant_upgraded.ps1
```

Run test check:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_test.ps1
```

Build clinical review pack:

```powershell
cd D:\MedAI_Workspace\MedAI\brain
.\run_build_clinical_review_pack.ps1
```

---

## What Is Usable Now

ใช้งานได้ตอนนี้:

- local research inference
- AI-assisted image annotation
- heatmap generation
- report generation
- test check
- case grouping
- clinical review pack preparation
- pre-clinical expert review preparation

เหมาะสำหรับ:

- research project
- academic demo
- engineering validation
- preparing cases for clinician feedback
- workflow prototype

---

## What Is Not Ready Yet

ยังไม่พร้อมสำหรับ:

- final diagnosis
- autonomous medical decision
- unsupervised hospital deployment
- replacing radiologist/clinician
- clinical-grade claim
- regulatory/compliance use

ยังขาด:

- expert ground truth
- clinical validation metrics
- DICOM workflow
- calibrated confidence
- uncertainty validation
- robust external dataset testing
- formal safety review


---

## What We Need Next

From Stage 3.2 onward, MedAI needs the following items to move toward stronger validation and safer clinical review readiness.

### 1. Medical Expert Input

Needed from a clinician, radiologist, or qualified medical reviewer:

- Expert ground truth: tumor / no tumor / uncertain
- Accepted lesion location
- Accepted bounding box or segmentation mask
- Subtype or class if clinically identifiable
- Clinical note explaining where the AI output is correct, wrong, or uncertain
- Clinical tradeoff guidance for false negatives and false positives

Why this matters:

This part requires clinical judgment. It should not be decided by the engineering team alone.

---

### 2. Better Dataset

Needed for stronger medical AI development:

- Clean brain MRI images, not screenshots or web images with text overlays
- Real positive and negative cases
- Clear train / validation / test split
- External test set from another source
- Clear labels such as bounding boxes or masks
- DICOM or metadata if available

Why this matters:

A model can look strong on one dataset but fail on real-world or out-of-distribution images.

---

### 3. Feedback Import Tool

Implemented:

- Import the completed `clinical_review_template.csv`
- Map expert feedback back to the original filename
- Separate accepted / rejected / uncertain cases
- Split accepted / rejected / uncertain / not-reviewed / unknown outcomes
- Produce CSV outputs ready for downstream error analysis

Status:

**Tool ready; waiting for expert-completed input**

---

### 4. Clinical Metrics Report

After expert ground truth exists, MedAI should calculate:

- Sensitivity / recall
- Specificity
- Precision
- False negative rate
- False positive rate
- Confusion matrix
- ROC-AUC if enough data exists
- PR-AUC if enough data exists

Why this matters:

Medical AI must measure missed findings carefully, especially false negatives.

---

### 5. Model and Threshold Improvement

Items to tune:

- Detector confidence threshold
- Soft-NMS and postprocess settings
- Anatomical guard
- Domain guard
- Stage-2 classifier support
- Confidence calibration
- Uncertainty estimation

Goal:

Reduce false negatives without creating too many false positives for clinicians to review.

---

### 6. Explainability Improvement

Needed later:

- Compare custom heatmap with Grad-CAM
- Add full `pytorch-grad-cam` runtime later
- Check whether heatmaps truly help review or become misleading
- Make heatmaps cleaner and easier to read
- Always separate confidence score from attention stability score

Warning:

Heatmap is a visual aid only. It is not proof of a lesion.

---

### 7. Workflow and UX

Needed for practical use:

- Easier-to-read reports
- Cleaner clinical review pack
- Less cluttered output folders
- Simple template for clinician feedback
- Wording that never implies AI replaces a doctor
- Lightweight dashboard or UI in the future

---

### 8. Deployment Readiness

Needed in Stage 5:

- DICOM support
- Anonymization
- Audit log
- Model versioning
- Config snapshot for every run
- ONNX export
- CPU inference optimization
- Reproducible environment
- Low-spec Windows compatibility

---

### 9. Safety and Documentation

Rules to keep:

- AI-assisted only
- Do not use as final diagnosis
- Human clinical review required
- Confidence is not clinically calibrated yet
- Document known limitations
- Document failure modes
- Document dataset assumptions
- Document model version and threshold settings

---

## Most Important Next Items

Recommended order:

1. Wait for or collect expert ground truth from the clinical review template
2. Import the completed feedback CSV
3. Build and generate the clinical metrics report
4. Tune threshold and guard logic from expert feedback
5. Add cleaner datasets, especially real negative cases
6. Move DICOM, calibration, uncertainty, and ONNX work into Stage 5

If no clinician is available yet, the best engineering-side next step is:

```text
Build the clinical metrics skeleton now,
then wait for expert-filled ground truth before calculating clinical metrics.
```

---

## Safety Warnings

สำคัญมาก:

- MedAI output is AI-assisted only
- Human clinical review is always required
- System output must not be treated as diagnosis
- Confidence score is not yet clinically calibrated
- Heatmap is explanatory support, not proof
- False negatives are especially risky in medical AI
- False positives can increase clinician workload
- Any real clinical use requires expert validation and governance

---

## Practical Capability Level

ตอนนี้ MedAI อยู่ระดับ:

**AI-assisted research prototype / pre-clinical review prototype**

แปลว่า:

ระบบใช้งานได้สำหรับช่วยเตรียมเคส ช่วยดูภาพเบื้องต้น ช่วยจัดกลุ่มเคส และช่วยสร้างเอกสารให้แพทย์ review แต่ยังไม่ใช่ระบบวินิจฉัยทางการแพทย์

---

## Short Version

MedAI ตอนนี้:

```text
Can run locally: YES
Can detect/localize suspicious brain regions: YES, prototype level
Can generate heatmap/report: YES
Can prepare clinical review pack: YES
Can replace doctor: NO
Can make final diagnosis: NO
Ready for expert review preparation: YES
Ready for clinical deployment: NO
```

Current stage:

```text
Stage 3.4 — Expert Feedback Import Ready
```

Next stage:

```text
Stage 3.5 — Generate clinical metrics report after expert feedback arrives
```


---

## Dataset Intake

See DATASET_INTAKE_INVENTORY.md for the current dataset audit, priority order, and safe import plan.



---

## Clinical AI Doctrine

See MEDAI_CLINICAL_AI_DOCTRINE.md for MedAI's assist-not-replace safety doctrine, traceability principles, and review workflow rules.
