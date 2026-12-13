# MedAI dataset benchmark snapshot

สรุปวันที่ 13 ธันวาคม 2569 จากผลรันที่บันทึกใน repo และเครื่องประเมิน ตัวเลขแต่ละแถวระบุ cohort และ split ที่ใช้วัด ไม่มีการรันโมเดลใหม่เพื่อจัดทำรายงานนี้

## Anatomy V9 เทียบ V10 บน validation เดียวกัน

V10 natural เป็นค่าเริ่มต้นสำหรับงานทดลองในแอป ส่วน V9 เป็นตัวอ้างอิง ทั้งคู่ใช้ภาพขนาด 768, confidence 0.07 และ NMS IoU 0.70 ในการเปรียบเทียบนี้ Sensitivity/Specificity คิดระดับภาพ ส่วน mAP คิดจากกรอบที่ตรวจจับ

| Dataset และจำนวนภาพ | รุ่น | Sensitivity | Specificity | mAP50 | mAP50–95 |
|---|---|---:|---:|---:|---:|
| FracAtlas validation · 603 | V9 | 71.95% | 92.51% | 43.86% | 19.91% |
| FracAtlas validation · 603 | V10 | 69.51% | 92.51% | 44.68% | 19.40% |
| GRAZPEDWRI-DX validation · 2,950 | V9 | 98.13% | 85.11% | 89.47% | 51.05% |
| GRAZPEDWRI-DX validation · 2,950 | V10 | 97.88% | 88.42% | 89.12% | 50.48% |

- FracAtlas: V10 ตรวจพบ 57/82 ภาพบวก เทียบกับ 59/82 ของ V9 และแจ้งบวกผิด 39 ภาพเท่ากัน
- GRAZPEDWRI-DX: V10 ลดภาพลบที่แจ้งบวกจาก 144 เหลือ 112 ภาพ และเพิ่มภาพบวกที่พลาดจาก 37 เป็น 42 ภาพ
- V10 ผ่าน 6 จาก 8 เกณฑ์ validation ขาด FracAtlas sensitivity และ GRAZ specificity ยังไม่มีผล V10 บน independent test และยังไม่พบผลฝึก V11 ในรายการ run ที่ตรวจ

หลักฐาน: [Model Registry](../shared/MODEL_REGISTRY.json), [V10 pilot protocol](design/ANATOMY_V10_PILOT_PROTOCOL_20260903.md) และ local run `anatomy_v10_balanced_pilot/20260902T172427678814Z_paired_3epoch_4096draws/metrics/comparison.json`.

## Anatomy V9 บน test ที่บันทึกไว้

ตั้ง threshold 0.10 จาก validation ก่อนรัน test รอบสมบูรณ์ ทีมเห็นผลบางส่วนจากความพยายามรันก่อนหน้า และ FracAtlas ไม่มี patient ID ที่ใช้ยืนยัน patient isolation ชุดนี้จึงเป็นผลทดสอบทางวิศวกรรมตามเงื่อนไขดังกล่าว

| Dataset | ภาพ | Sensitivity (TP/positives) | Specificity (TN/negatives) | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|---:|
| FracAtlas test | 513 | 55.56% (35/63) | 96.00% (432/450) | 37.52% | 15.58% |
| GRAZPEDWRI-DX test | 3,775 | 95.97% (2,190/2,282) | 86.00% (1,284/1,493) | 88.12% | 50.11% |

หลักฐาน: local run `anatomy_multisource_v9_yolo/20260901T072658Z_yolo11s_img768/evaluation/evaluation_summary.json` และ [V9 evaluation notes](design/ANATOMY_V9_EVALUATOR_RECOVERY_20260902.md).

## Brain และ Wrist

| รุ่น | ชุดและหน่วยวัด | ผลที่เก็บไว้ | ขอบเขตการอ่าน |
|---|---|---|---|
| Brain `brain_merged_v3s` | MRI detection, `brain_detection_yolov11` internal validation, epoch 63 | mAP50 95.25%, mAP50–95 72.74% | กรอบ lesion ของ detector สามคลาส |
| Brain `brain_resnet18_epic_merged` | MRI classification, Epic+CSCR merged internal test, 4,014 ภาพ | Accuracy 98.36%, weighted F1 98.35% | ผล classifier สี่คลาส ขอบเขตการแยกคนข้ามชุดยังไม่ได้ยืนยันด้วยหลักฐานใน snapshot นี้ |
| Wrist V4 | Wrist V6 group-clean test, 5,638 ภาพ | mAP50 90.30%, mAP50–95 52.14%, sensitivity 96.87%, specificity 91.15% | ตัวอ้างอิงย้อนหลัง V4 เคยฝึกจากข้อมูลที่เกี่ยวข้องกับบางภาพของ test |
| Wrist V6 | Wrist V6 group-clean test, 5,638 ภาพ | mAP50 82.13%, mAP50–95 44.10%, sensitivity 91.69%, specificity 90.27% | รุ่นที่ฝึกแบบจัดกลุ่มและไม่ผ่านเกณฑ์เลื่อนรุ่น |

หลักฐาน: `shared/runs/detect/brain_merged_v3s/results.csv`, `shared/runs/classify/brain_resnet18_epic_merged/training_summary.json`, [Brain status](../brain/CURRENT_STAGE.md), `wrist/evaluations/{v4_on_v6_group_clean_test,v6_group_clean_test}/evaluation_summary.json` และ [Wrist promotion decision](../wrist/WRIST_V6_PROMOTION_DECISION.md).

## ชุดข้อมูลที่ยังไม่มีคะแนน MedAI ในรอบนี้

| Dataset | หลักฐานที่มี | ผลที่ยังขาด |
|---|---|---|
| OrthoFrac-XR v2 | ตรวจอ่านครบ 1,493 ภาพ พบภาพซ้ำ 2 คู่ มี label ระดับภาพ ขาด patient ID และพิกัดรอยหัก | Classification benchmark ที่กำหนด label และชุดประเมินไว้ |
| PlaTiF Part 1–4 | 150 ผู้ป่วย จาก metadata 186 ราย อ่าน MAT ตัวอย่างผ่าน 8 ไฟล์ Part 5 ยังขาด | Tibial plateau detection/classification หรือ tibia segmentation ตาม task ที่กำหนด |
| MURA v1.1 | รายงาน intake เดิมมี 40,005 ภาพ จาก 14,656 studies ใน archive train/validation ที่เคยตรวจ | MedAI study-level normal/abnormal score บน split ที่ระบุ |
| CheXpert, VinDr-CXR, MIMIC-CXR และชุด chest อื่น | มีรายการแหล่งข้อมูลและ benchmark references ใน registry | คะแนนโมเดล MedAI บน chest cohorts |

แหล่งข้อมูล: [OrthoFrac-XR v2](https://doi.org/10.6084/m9.figshare.32021085.v2), [PlaTiF](https://zenodo.org/records/18007397), [MURA challenge](https://stanfordmlgroup.github.io/competitions/mura/), [X-ray source registry](../datasets/registry/xray_sources.json).

การเทียบกับงานตีพิมพ์ใช้เป็นบริบทได้ ชุดทดสอบ วิธีแบ่งข้อมูล และนิยามผลลัพธ์ของแต่ละงานต้องตรงกันก่อนสรุปอันดับ ตัวเลข FracAtlas กับ GRAZ วัดคนละ cohort และคะแนน Brain classification วัดคนละ task กับ mAP จึงรายงานแยกโดยไม่รวมเป็น accuracy เดียวของ MedAI. [Anatomy literature benchmark catalogue](../anatomy/benchmarks/anatomy_sota_reference.json)
