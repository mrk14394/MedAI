# MedAI External Model Benchmark

**Evaluated on 14 December 2026**

MedAI is research software for 2D medical image analysis. The benchmark covers MRI slice classification and bounding-box detection on brain images and musculoskeletal radiographs.

[Thai version / ฉบับภาษาไทย](#ฉบับภาษาไทย) · [MedAI checkpoints](../../../release/models/) · [Aggregate results and SHA-256 hashes](results.json)

## Summary of results

- **Brain MRI classification.** ResNet18 V2 trailed EfficientNet-B0 by 1.90 percentage points in accuracy on the official BRISC test split, which overlaps with the local training data. On BVH, both locally evaluated classifiers scored below 30%, with MedAI 3.21 points behind the external ResNet50.
- **Brain tumor and fracture localization.** Brain V3s trailed Bezier-YOLO-l by 33.32 points in box mAP50–95 on the tumor-positive BRISC cohort. On GRAZPEDWRI-DX, Anatomy V10 and Wrist V4 led YOLOv10-L by 6.92 and 8.94 points in mAP50. They trailed by 8.54 and 5.82 points in mAP50–95, which averages performance at successively stricter box-overlap thresholds. The FracAtlas advantage was measured on a shared test subset with nine fracture-positive images.
- **Legacy models.** The Tumor detector’s ranking reversed across the two test cohorts. Medical5 has an internal baseline result and no verified external comparator covering all eight classes.

## Published comparisons on BRISC

The table pairs MedAI results with published results on the corresponding official BRISC test cohorts. The difference is MedAI minus the comparator, in percentage points. For detection, the two values are bounding-box mAP at IoU 0.50 and mean AP across IoU thresholds from 0.50 to 0.95.

| MedAI model | External comparator | Test cohort | Metrics | MedAI (%) | Comparator (%) | Difference (pp) |
|---|---|---|---|---:|---:|---:|
| Brain ResNet18 Epic Merged V2 | EfficientNet-B0 | BRISC, 1,000 MRI slices, 4 classes | Accuracy / weighted F1 | 97.30 / 97.22 | 99.20 / 99.20 | −1.90 / −1.98 |
| Brain Detector V3s | Bezier-YOLO-l | BRISC, 860 tumor-positive MRI slices, 3 classes | Box mAP50 / mAP50–95 | 77.22 / 38.98 | 94.80 / 72.30 | −17.58 / −33.32 |

EfficientNet-B0 led the BRISC dataset authors’ classification comparison. Its results are means across three runs. The Bezier-YOLO-l values are the box metrics in Table 4. Its authors report that the evaluation code and trained weights are unavailable publicly. A file-level audit found exact matches between the BRISC test images and files in the local training directories for the classifier (638 images) and detector (216 images). These overlaps limit conclusions about performance on unseen patients. [BRISC dataset](https://zenodo.org/records/17524350) · [Fateh et al., Table 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12982668/#Tab4) · [Bezier-YOLO, Table 4 and code availability](https://www.nature.com/articles/s41598-026-71696-8_reference.pdf#page=11)

## Comparisons using a common evaluator

Each comparison uses identical test images and labels for both models. In the detection rows, the metrics are **box mAP50 / mAP50–95**.

| MedAI model | External comparator | Test cohort | Metrics | MedAI (%) | Comparator (%) | Difference (pp) |
|---|---|---|---|---:|---:|---:|
| Brain ResNet18 Epic Merged V2 | Abuzaid01 ResNet50 | BVH, 873 slices, 2 annotated classes and 4 output classes | Accuracy | 25.43 | 28.64 | −3.21 |
| Anatomy V10 natural | MHkhan50 YOLO11s | FracAtlas, 77 radiographs held out by both projects | Box mAP | 29.02 / 17.36 | 21.44 / 9.15 | +7.59 / +8.21 |
| Anatomy V10 natural | Ahmed and Manaf YOLOv10-L | GRAZPEDWRI-DX, 3,775 radiographs, fracture class | Box mAP | 87.28 / 48.80 | 80.36 / 57.34 | +6.92 / −8.54 |
| Wrist V4 | Ahmed and Manaf YOLOv10-L | GRAZPEDWRI-DX, same 3,775 radiographs | Box mAP | 89.29 / 51.52 | 80.36 / 57.34 | +8.94 / −5.82 |
| Tumor YOLO11s (legacy) | ACE-V1.1 | BRISC, 1,000 MRI slices, tumor types combined into one class | Box mAP | 3.97 / 0.89 | 90.22 / 57.86 | −86.25 / −56.97 |
| Tumor YOLO11s (legacy) | ACE-V1.1 | Tumor dataset, 56 tumor-positive test images | Box mAP | 95.23 / 41.16 | 6.24 / 1.50 | +88.99 / +39.66 |
| Medical5 YOLO11n (legacy) | No verified external comparator for all eight classes | Medical5, 301 test images | Box mAP | 50.35 / 24.88 | — | — |

### Interpretation and limitations

- **BVH.** MedAI classified 222 of 873 slices correctly, and the external ResNet50 classified 250 correctly. For that checkpoint, the local evaluator reconstructed the classification head from the published tensors and used 224-pixel inputs with ImageNet normalization because the publisher provided limited preprocessing detail. The aggregate results also include a separate comparison against published predictions on 992 matched BRISC slices. After applying MedAI’s similarity filter to that cohort, 139 slices remained, predominantly from the no-tumor class. [BVH dataset](https://zenodo.org/records/7047164) · [ResNet50 checkpoint](https://huggingface.co/Abuzaid01/brain-tumor-resnet50-classifier) · [Vajjhala et al.](https://doi.org/10.3390/info17111175) · [Published predictions](https://zenodo.org/records/23509288)
- **FracAtlas.** Of the 513 images in the MedAI test split, 362 were in the comparator’s training split and 74 were in its validation split. On all 513 images, MedAI scored 33.43 / 13.53% and the comparator scored 40.97 / 17.14%. The 77 jointly held-out images include nine fracture-positive radiographs. FracAtlas lacks patient identifiers, which prevents verification of patient-level separation. [FracAtlas dataset](https://doi.org/10.6084/m9.figshare.22363012.v7) · [YOLO11s checkpoint](https://huggingface.co/MHkhan50/fracatlas-convnext-tiny) · [Comparator split](https://github.com/MHKhan50/fracatlas-fracture-benchmark/blob/main/results/kaggle-2026-11-21/split.csv)
- **GRAZPEDWRI-DX.** Both MedAI models achieved higher mAP50, and YOLOv10-L achieved higher mAP50–95. YOLOv10-M scored 80.57 / 57.31%. All models received 640-pixel inputs, and scoring used the fracture class from the external nine-class models. The Anatomy test split was grouped by patient. At least 110 images in this cohort matched files from Wrist V4’s training split. The external models’ training overlap could not be verified at the image level. [GRAZPEDWRI-DX dataset](https://doi.org/10.6084/m9.figshare.14825193) · [Ahmed and Manaf](https://arxiv.org/abs/2407.15689) · [Published weights](https://doi.org/10.6084/m9.figshare.26343553)
- **Legacy Tumor detector.** The ranking reversed across the two cohorts. ACE-V1.1 was developed using BRISC, and the MedAI detector was trained on data from the same source as the 56-image test cohort. That cohort contains only tumor-positive images. In a separate comparison on the same 56 images at 256 pixels, MedAI scored 77.79 / 26.48% and BrainScanAI scored 2.00 / 0.50%. [ACE-V1.1](https://huggingface.co/LexBwmn/ACE-V1) · [BrainScanAI](https://huggingface.co/shahriarhd/brain-scan-ai-yolov11-seg) · [Tumor dataset](https://app.roboflow.com/pasudes-workspace/brain-tumor-detection-o0ggc-gorvo/1)
- **Medical5.** The score covers all eight classes in the checkpoint and dataset. The project’s one-epoch baseline scored 2.85 / 1.27% on the same split. The evidence available for this benchmark supports an internal comparison only. [Medical5 dataset](https://universe.roboflow.com/pasudes-workspace/medical-5-ek6rq/dataset/1)

### Evaluation method

Evaluation used fixed checkpoints. Classification used top-1 predictions. Detection used Ultralytics box matching and AP across IoU thresholds from 0.50 to 0.95, with a confidence floor of 0.001 and a maximum of 300 boxes per image. Models with non-maximum suppression used NMS IoU 0.70. The YOLOv10 comparators retained their native end-to-end detection heads. Comparisons against published results retain the authors’ evaluation protocols. These results measure image-level performance in a research setting. [Aggregate results](results.json)

## ฉบับภาษาไทย

### ผลประเมิน MedAI เทียบกับโมเดลภายนอก

**ประเมินเมื่อ 14 ธันวาคม 2569**

MedAI เป็นซอฟต์แวร์วิจัยเพื่อวิเคราะห์ภาพทางการแพทย์สองมิติ การประเมินครอบคลุมการจำแนกภาพ MRI สมองรายภาพ และการตรวจจับตำแหน่งด้วยกรอบในภาพสมองและภาพรังสีระบบกระดูกและกล้ามเนื้อ

[ไฟล์น้ำหนักโมเดล MedAI](../../../release/models/) · [ผลรวมและค่า SHA-256](results.json)

### สรุปผล

- **การจำแนกภาพ MRI สมอง** ResNet18 V2 ตาม EfficientNet-B0 อยู่ 1.90 จุดเปอร์เซ็นต์ใน accuracy บนชุดทดสอบทางการของ BRISC ซึ่งมีภาพซ้ำกับข้อมูลฝึกในเครื่อง บน BVH โมเดลทั้งสองที่รันประเมินได้ accuracy ต่ำกว่า 30% โดย MedAI ตาม ResNet50 ภายนอก 3.21 จุด
- **การตรวจตำแหน่งเนื้องอกและกระดูกหัก** Brain V3s ตาม Bezier-YOLO-l อยู่ 33.32 จุดใน box mAP50–95 บนชุด BRISC ที่พบเนื้องอก บน GRAZPEDWRI-DX รุ่น Anatomy V10 และ Wrist V4 นำ YOLOv10-L อยู่ 6.92 และ 8.94 จุดใน mAP50 และตามอยู่ 8.54 และ 5.82 จุดใน mAP50–95 ซึ่งเฉลี่ยผลจากหลายเกณฑ์ความซ้อนทับของกรอบที่เข้มขึ้นตามลำดับ ส่วนผลที่ MedAI ได้คะแนนสูงกว่าบน FracAtlas มาจากชุดทดสอบร่วมที่มีกระดูกหัก 9 ภาพ
- **โมเดลรุ่นเดิม** ลำดับคะแนนของ Tumor กลับทิศเมื่อเปลี่ยนชุดทดสอบ ส่วน Medical5 มีผลเทียบภายในโครงการ และยังไม่มีคู่เทียบภายนอกที่ยืนยันได้ว่าครอบคลุมทั้ง 8 คลาส

### ผลเทียบกับงานตีพิมพ์บน BRISC

ตารางใช้ผลจากชุดทดสอบทางการของ BRISC ตามขอบเขตของแต่ละงาน ส่วนต่างคำนวณจากคะแนน MedAI ลบคะแนนคู่เทียบ มีหน่วยเป็นจุดเปอร์เซ็นต์ สำหรับงานตรวจจับ ตัวเลขสองค่าได้แก่ mAP ของกรอบที่ IoU 0.50 และค่าเฉลี่ย AP ที่ IoU ตั้งแต่ 0.50 ถึง 0.95

| โมเดล MedAI | โมเดลเปรียบเทียบ | ชุดทดสอบ | ตัวชี้วัด | MedAI (%) | คู่เทียบ (%) | ส่วนต่าง (จุด) |
|---|---|---|---|---:|---:|---:|
| Brain ResNet18 Epic Merged V2 | EfficientNet-B0 | BRISC, MRI 1,000 ภาพ, 4 คลาส | Accuracy / weighted F1 | 97.30 / 97.22 | 99.20 / 99.20 | −1.90 / −1.98 |
| Brain Detector V3s | Bezier-YOLO-l | BRISC, MRI ที่พบเนื้องอก 860 ภาพ, 3 คลาส | Box mAP50 / mAP50–95 | 77.22 / 38.98 | 94.80 / 72.30 | −17.58 / −33.32 |

EfficientNet-B0 ได้คะแนนสูงสุดในการเปรียบเทียบของผู้จัดทำ BRISC โดยรายงานค่าเฉลี่ยจากการประเมินสามรอบ คะแนนของ Bezier-YOLO-l ใช้ตัวชี้วัดระดับกรอบจากตารางที่ 4 ผู้วิจัยระบุว่ายังไม่มีโค้ดประเมินและน้ำหนักโมเดลเผยแพร่สาธารณะ การตรวจระดับไฟล์พบภาพจาก BRISC test ตรงกับไฟล์ในโฟลเดอร์ฝึกของ classifier 638 ภาพ และของ detector 216 ภาพ ความซ้ำนี้จำกัดการตีความผลสำหรับผู้ป่วยที่โมเดลไม่เคยพบ [ชุดข้อมูล BRISC](https://zenodo.org/records/17524350) · [Fateh และคณะ ตารางที่ 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12982668/#Tab4) · [Bezier-YOLO ตารางที่ 4 และการเผยแพร่โค้ด](https://www.nature.com/articles/s41598-026-71696-8_reference.pdf#page=11)

### ผลประเมินด้วยวิธีคำนวณเดียวกัน

แต่ละแถวใช้ภาพและป้ายกำกับเดียวกันสำหรับทั้งสองโมเดล ผลตรวจจับแสดงเป็น **Box mAP50 / mAP50–95**

| โมเดล MedAI | โมเดลเปรียบเทียบ | ชุดทดสอบ | ตัวชี้วัด | MedAI (%) | คู่เทียบ (%) | ส่วนต่าง (จุด) |
|---|---|---|---|---:|---:|---:|
| Brain ResNet18 Epic Merged V2 | Abuzaid01 ResNet50 | BVH 873 ภาพ มีป้ายกำกับ 2 คลาสและโมเดลทำนายได้ 4 คลาส | Accuracy | 25.43 | 28.64 | −3.21 |
| Anatomy V10 natural | MHkhan50 YOLO11s | FracAtlas 77 ภาพที่ทั้งสองโครงการกันไว้ทดสอบ | Box mAP | 29.02 / 17.36 | 21.44 / 9.15 | +7.59 / +8.21 |
| Anatomy V10 natural | Ahmed และ Manaf YOLOv10-L | GRAZPEDWRI-DX 3,775 ภาพ เฉพาะคลาสกระดูกหัก | Box mAP | 87.28 / 48.80 | 80.36 / 57.34 | +6.92 / −8.54 |
| Wrist V4 | Ahmed และ Manaf YOLOv10-L | GRAZPEDWRI-DX 3,775 ภาพชุดเดียวกัน | Box mAP | 89.29 / 51.52 | 80.36 / 57.34 | +8.94 / −5.82 |
| Tumor YOLO11s (รุ่นเดิม) | ACE-V1.1 | BRISC 1,000 ภาพ รวมชนิดเนื้องอกเป็นคลาสเดียว | Box mAP | 3.97 / 0.89 | 90.22 / 57.86 | −86.25 / −56.97 |
| Tumor YOLO11s (รุ่นเดิม) | ACE-V1.1 | ชุด Tumor 56 ภาพที่พบเนื้องอก | Box mAP | 95.23 / 41.16 | 6.24 / 1.50 | +88.99 / +39.66 |
| Medical5 YOLO11n (รุ่นเดิม) | ยังไม่พบคู่เทียบภายนอกที่ยืนยันได้ว่าครอบคลุมทั้ง 8 คลาส | ชุดทดสอบ Medical5 301 ภาพ | Box mAP | 50.35 / 24.88 | — | — |

### การตีความและข้อจำกัด

- **BVH** MedAI จำแนกถูก 222 จาก 873 ภาพ ส่วน ResNet50 ภายนอกจำแนกถูก 250 ภาพ การประเมิน ResNet50 ประกอบหัวจำแนกตามเทนเซอร์ที่เผยแพร่ และใช้ภาพขนาด 224 พิกเซลกับ ImageNet normalization เนื่องจากผู้เผยแพร่ให้รายละเอียดการเตรียมภาพไว้จำกัด ไฟล์ผลรวมยังมีผลเทียบกับคำทำนายที่เผยแพร่สำหรับ BRISC 992 ภาพ หลังใช้ตัวกรองความคล้ายของ MedAI เหลือ 139 ภาพ ซึ่งส่วนใหญ่อยู่ในคลาสไม่พบเนื้องอก [ชุดข้อมูล BVH](https://zenodo.org/records/7047164) · [ResNet50](https://huggingface.co/Abuzaid01/brain-tumor-resnet50-classifier) · [Vajjhala และคณะ](https://doi.org/10.3390/info17111175) · [ผลทำนายที่เผยแพร่](https://zenodo.org/records/23509288)
- **FracAtlas** จากชุดทดสอบ MedAI 513 ภาพ มี 362 ภาพอยู่ในชุดฝึกและ 74 ภาพอยู่ในชุดตรวจสอบความถูกต้องของคู่เทียบ เมื่อประเมินครบ 513 ภาพ MedAI ได้ 33.43 / 13.53% และคู่เทียบได้ 40.97 / 17.14% ชุดทดสอบร่วม 77 ภาพมีภาพกระดูกหัก 9 ภาพ และ FracAtlas ไม่มีตัวระบุผู้ป่วยสำหรับยืนยันการแยกข้อมูลระดับผู้ป่วย [ชุดข้อมูล FracAtlas](https://doi.org/10.6084/m9.figshare.22363012.v7) · [YOLO11s](https://huggingface.co/MHkhan50/fracatlas-convnext-tiny) · [การแบ่งชุดของคู่เทียบ](https://github.com/MHKhan50/fracatlas-fracture-benchmark/blob/main/results/kaggle-2026-11-21/split.csv)
- **GRAZPEDWRI-DX** โมเดล MedAI ทั้งสองตัวได้ mAP50 สูงกว่า และ YOLOv10-L ได้ mAP50–95 สูงกว่า ส่วน YOLOv10-M ได้ 80.57 / 57.31% ทุกโมเดลรับภาพขนาด 640 พิกเซล การประเมินใช้เฉพาะคลาสกระดูกหักจากโมเดลภายนอกที่ฝึก 9 คลาส ชุดทดสอบของ Anatomy แบ่งตามกลุ่มผู้ป่วย พบภาพอย่างน้อย 110 ภาพตรงกับไฟล์ฝึกของ Wrist V4 และยังยืนยันความซ้ำระดับภาพกับชุดฝึกของคู่เทียบไม่ได้ [ชุดข้อมูล GRAZPEDWRI-DX](https://doi.org/10.6084/m9.figshare.14825193) · [Ahmed และ Manaf](https://arxiv.org/abs/2407.15689) · [น้ำหนักที่เผยแพร่](https://doi.org/10.6084/m9.figshare.26343553)
- **Tumor รุ่นเดิม** ลำดับคะแนนกลับทิศระหว่างสองชุด ACE-V1.1 ใช้ BRISC ในการพัฒนา ส่วน MedAI ฝึกด้วยข้อมูลจากแหล่งเดียวกับชุดทดสอบ 56 ภาพ ซึ่งทุกภาพพบเนื้องอก เมื่อประเมินอีกครั้งบน 56 ภาพเดิมที่ขนาด 256 พิกเซล MedAI ได้ 77.79 / 26.48% และ BrainScanAI ได้ 2.00 / 0.50% [ACE-V1.1](https://huggingface.co/LexBwmn/ACE-V1) · [BrainScanAI](https://huggingface.co/shahriarhd/brain-scan-ai-yolov11-seg) · [ชุดข้อมูล Tumor](https://app.roboflow.com/pasudes-workspace/brain-tumor-detection-o0ggc-gorvo/1)
- **Medical5** คะแนนครอบคลุมทั้ง 8 คลาสในโมเดลและชุดข้อมูล โมเดลอ้างอิงภายในที่ฝึกหนึ่ง epoch ได้ 2.85 / 1.27% บนชุดทดสอบเดียวกัน หลักฐานที่มีรองรับการเปรียบเทียบภายในโครงการ [ชุดข้อมูล Medical5](https://universe.roboflow.com/pasudes-workspace/medical-5-ek6rq/dataset/1)

### วิธีประเมิน

ใช้ไฟล์น้ำหนักที่ตรึงไว้ การจำแนกใช้คำทำนายอันดับแรก การตรวจจับใช้การจับคู่กรอบและคำนวณ AP ของ Ultralytics ที่ IoU 0.50 ถึง 0.95 โดยกำหนดคะแนนความเชื่อมั่นขั้นต่ำ 0.001 และสูงสุด 300 กรอบต่อภาพ โมเดลที่ใช้ non-maximum suppression ใช้ NMS IoU 0.70 ส่วน YOLOv10 ใช้หัวตรวจจับแบบ end-to-end ตามสถาปัตยกรรมเดิม คะแนนอ้างอิงจากบทความใช้วิธีประเมินของผู้วิจัย ผลทั้งหมดวัดประสิทธิภาพระดับภาพในบริบทการวิจัย [ผลรวมจากการประเมิน](results.json)
