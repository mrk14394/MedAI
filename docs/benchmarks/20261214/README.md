# MedAI | External benchmark

**14 ธันวาคม 2569** · [Checkpoint ของ MedAI ทั้ง 6 งาน](../../release/models/) · [ผลรวมจาก evaluator และ SHA-256](results.json)

เทียบโมเดลด้วยภาพชุดเดียวกันในแต่ละแถว ส่วนต่างคิดจาก **MedAI ลบคู่เทียบ** หน่วยเป็นจุดเปอร์เซ็นต์ สำหรับงานตรวจจับใช้ **Box mAP50 / mAP50–95** ซึ่งให้ความสำคัญกับความแม่นของตำแหน่งกรอบมากขึ้นเมื่อเพิ่ม IoU

## เทียบกับผลงานตีพิมพ์บน BRISC

| งานและโมเดลของเรา | คู่เทียบ | ชุดทดสอบ | Metric | MedAI | คู่เทียบ | ส่วนต่าง |
|---|---|---|---|---:|---:|---:|
| Brain · Epic Merged V2 | EfficientNet-B0 | BRISC test · 1,000 ภาพ · 4 คลาส | Accuracy / weighted F1 | 97.30 / 97.22% | 99.20 / 99.20% | **−1.90 / −1.98** |
| Brain · Detector V3s | Bezier-YOLO-l | BRISC test · 860 ภาพมีเนื้องอก · 3 คลาส | Box mAP | 77.22 / 38.98% | 94.80 / 72.30% | **−17.58 / −33.32** |

EfficientNet-B0 เป็นรุ่นที่ได้คะแนนสูงสุดในตารางของผู้จัดทำ BRISC รายงานค่าเฉลี่ยสามรอบ ส่วน Bezier-YOLO-l ใช้ **Box AP จากตาราง 4** ผู้วิจัยระบุว่าไม่มีโค้ดประเมินและน้ำหนักให้รันซ้ำ ค่าของคู่เทียบทั้งสองมาจากบทความ การตรวจด้วยไฟล์ที่มีในเครื่องพบว่า 638 ภาพของ test ตรงกับโฟลเดอร์ Training ของ classifier และ 216 ภาพตรงกับโฟลเดอร์ train ของ detector คะแนน BRISC จึงวัดระยะห่างบน benchmark นี้ได้ แต่ยังใช้ยืนยันการทดสอบกับผู้ป่วยใหม่ไม่ได้ [BRISC dataset](https://zenodo.org/records/17524350) · [Fateh et al., ตาราง 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12982668/#Tab4) · [Bezier-YOLO, ตาราง 4](https://www.nature.com/articles/s41598-026-71696-8_reference.pdf#page=11)

## รันด้วย evaluator เดียวกัน

| งานและโมเดลของเรา | คู่เทียบ | ภาพชุดเดียวกัน | Metric | MedAI | คู่เทียบ | ส่วนต่าง |
|---|---|---|---|---:|---:|---:|
| Brain · Epic Merged V2 | Abuzaid01 ResNet50 | BVH · 873 ภาพ · 2 คลาสจริง 4 คลาสทำนาย | Accuracy | 25.43% | 28.64% | **−3.21** |
| Anatomy · V10 | MHkhan50 YOLO11s | FracAtlas · 77 ภาพที่อยู่ใน test ของทั้งสองฝั่ง | Box mAP | 29.02 / 17.36% | 21.44 / 9.15% | **+7.59 / +8.21** |
| Anatomy · V10 | Ahmed et al. YOLOv10-L | GRAZ · 3,775 ภาพ · คลาส fracture | Box mAP | 87.28 / 48.80% | 80.36 / 57.34% | **+6.92 / −8.54** |
| Wrist · V4 | Ahmed et al. YOLOv10-L | GRAZ · 3,775 ภาพเดียวกัน | Box mAP | 89.29 / 51.52% | 80.36 / 57.34% | **+8.94 / −5.82** |
| Tumor · YOLO11s (legacy) | ACE-V1.1 | BRISC test · 1,000 ภาพ · รวมเป็นคลาส tumor | Box mAP | 3.97 / 0.89% | 90.22 / 57.86% | **−86.25 / −56.97** |
| Tumor · YOLO11s (legacy) | ACE-V1.1 | Tumor test · 56 ภาพ · มีเนื้องอกทุกภาพ | Box mAP | 95.23 / 41.16% | 6.24 / 1.50% | **+88.99 / +39.66** |
| Medical5 · YOLO11n (legacy) | ยังไม่พบโมเดลภายนอกที่ให้กรอบครบ 8 คลาส | Medical5 test · 301 ภาพ | Box mAP | 50.35 / 24.88% | — | — |

### ขอบเขตของผล

- **Brain classifier บน BVH** · MedAI ถูก 222/873 ภาพ และ ResNet50 ถูก 250/873 ภาพ ทั้งคู่มี accuracy ต่ำบนชุดข้ามแหล่งนี้ การรัน ResNet50 ใช้ ImageNet normalization ที่ 224 px และสร้างหัวจำแนกตาม tensor ใน checkpoint โดยผู้เผยแพร่ไม่ได้ระบุ preprocessing ครบ ส่วนผล BRISC อีกชุดที่คำนวณจาก predictions ของงาน Vajjhala et al. มี 992 ภาพตรงกัน ระบุแยกไว้ในผลดิบ ชุดย่อยที่ผ่านตัวกรองภาพซ้ำของ MedAI เหลือ 139 ภาพในงานนั้นและส่วนใหญ่เป็นภาพลบ [BVH](https://zenodo.org/records/7047164) · [Abuzaid01 ResNet50](https://huggingface.co/Abuzaid01/brain-tumor-resnet50-classifier) · [Vajjhala et al.](https://doi.org/10.3390/info17111175) · [ไฟล์ predictions](https://zenodo.org/records/23509288)
- **Anatomy บน FracAtlas** · test ของ MedAI มี 513 ภาพ ในจำนวนนี้ 362 อยู่ใน train และ 74 อยู่ใน validation ของคู่เทียบ พอใช้ทั้ง 513 ภาพ MedAI ได้ 33.43 / 13.53% และคู่เทียบได้ 40.97 / 17.14% ส่วนแถวหลักใช้ 77 ภาพที่อยู่ใน test ทั้งคู่ มีเพียง 9 ภาพที่พบกระดูกหัก และ FracAtlas ไม่มี patient ID คะแนนจึงยังบอกอันดับจากผู้ป่วยใหม่ไม่ได้ [FracAtlas](https://doi.org/10.6084/m9.figshare.22363012.v7) · [YOLO11s](https://huggingface.co/MHkhan50/fracatlas-convnext-tiny) · [Split ของคู่เทียบ](https://github.com/MHKhan50/fracatlas-fracture-benchmark/blob/main/results/kaggle-2026-11-21/split.csv)
- **Anatomy / Wrist บน GRAZ** · ที่ IoU 0.50 ทั้งสองรุ่น MedAI ได้ AP สูงกว่า แต่ YOLOv10-L ได้ AP สูงกว่าเมื่อเฉลี่ย IoU 0.50 ถึง 0.95 คะแนน YOLOv10-M ใกล้กันที่ 80.57 / 57.31% ใช้ test ที่แบ่งกลุ่มผู้ป่วยสำหรับ Anatomy แต่ประวัติของ Wrist V4 ระบุว่าอย่างน้อย 110 ภาพในชุดนี้ตรงกับไฟล์ฝึกเดิม การจับคู่ชุดฝึกของ Ahmed แบบรายภาพยังยืนยันไม่ได้ การทดสอบใช้เฉพาะกรอบ fracture จาก detector ภายนอกที่ฝึก 9 คลาส เทียบที่ 640 px ทุกตัว [GRAZPEDWRI-DX](https://doi.org/10.6084/m9.figshare.14825193) · [Ahmed และ Manaf](https://arxiv.org/abs/2407.15689) · [น้ำหนักจากผู้วิจัย](https://doi.org/10.6084/m9.figshare.26343553)
- **Tumor legacy** · คะแนนกลับทิศระหว่างสองแหล่ง ACE ใช้ BRISC ในการพัฒนา และ MedAI ฝึกจากแหล่งเดียวกับ test 56 ภาพ แถวนั้นไม่มีภาพลบ ส่วนต่างทั้งสองชุดแสดงว่าผลขึ้นกับแหล่งภาพมาก คู่เทียบ BrainScanAI ก็ประเมินบน 56 ภาพเดียวกันที่ 256 px ได้ 2.00 / 0.50% ขณะที่ MedAI ได้ 77.79 / 26.48% [ACE-V1.1](https://huggingface.co/LexBwmn/ACE-V1) · [BrainScanAI](https://huggingface.co/shahriarhd/brain-scan-ai-yolov11-seg) · [Tumor dataset](https://app.roboflow.com/pasudes-workspace/brain-tumor-detection-o0ggc-gorvo/1)
- **Medical5** · คงผลภายในบน test 301 ภาพไว้และเว้นส่วนต่างภายนอก เพราะยังไม่มีคู่เทียบที่ยืนยันกรอบตรงครบทั้ง 8 คลาส รุ่น smoke หนึ่ง epoch ของโครงการได้ 2.85 / 1.27% บน test เดียวกัน [Medical5 dataset](https://universe.roboflow.com/pasudes-workspace/medical-5-ek6rq/dataset/1)

## วิธีประเมิน

ตรึง checkpoint เดิมก่อนทดสอบ งานจำแนกใช้ top-1 และงานตรวจจับใช้ Ultralytics box matching และ AP ที่ IoU 0.50 ถึง 0.95 ด้วย confidence floor 0.001, NMS IoU 0.70 สำหรับโมเดลที่ใช้ NMS และไม่เกิน 300 กรอบต่อภาพ โมเดล YOLOv10 ใช้หัว end-to-end ของตนเอง ผลจากบทความแสดงตาม evaluator ของผู้วิจัย การทดสอบวัดผลระดับภาพสำหรับการวิจัย [ไฟล์ผลรวม](results.json)
