# MedAI

Medical image analysis for fracture detection and brain MRI research · [ภาษาไทย](#ภาษาไทย)

**How close can we get to the fracture?** On 3,775 pediatric wrist radiographs, MedAI’s Wrist V4 scored 89.29% mAP50, nearly nine points ahead of YOLOv10-L. Ask for a tighter fit around the fracture and YOLOv10-L takes the lead. That gap is what I want to close.

[Research code](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd) · [Six model checkpoints](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd/release/models) · [Benchmark report and sources](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd/docs/benchmarks/20261214) · [Knee CT pipeline](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd/anatomy/ct_fracture)

## Inside the project

MedAI uses YOLO to locate fractures on X-rays and tumors on brain MRI slices. A separate ResNet18 classifies MRI slices. Grad-CAM highlights regions that influenced the classifier’s decision. The detectors draw boxes. Pixel-level lesion segmentation is still a research goal.

The [3D workflow](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd/docs/design/FRACTURE_3D_ROADMAP.md) starts with a knee CT series, reviewed bone labels and manually selected landmarks. It supports distance measurements in millimeters and mesh export for AR and 3D printing. The pipeline has been tested on synthetic data. The [mobile AR demo](https://medai-tibia-ar-demo.vercel.app/) uses a PrintAnatomy teaching model by Andreas Lindner and Marc Lazarovici (CC BY-NC 4.0).

## Where the models stand

Both wrist detectors and the reference model were evaluated on the same GRAZPEDWRI-DX images. The first score uses a single overlap threshold. The second averages ten thresholds from 0.50 to 0.95, rewarding closer localization.

| Detector | mAP50 | mAP50–95 |
| --- | ---: | ---: |
| MedAI Anatomy V10 | 87.28% | 48.80% |
| MedAI Wrist V4 | **89.29%** | 51.52% |
| YOLOv10-L | 80.36% | **57.34%** |

At least 110 test images matched Wrist V4 training files exactly. On FracAtlas, Anatomy V10 scored **17.36%** mAP50–95 against **9.15%** for YOLO11s. Only nine of the 77 shared test images contained fractures.

Brain MRI is the tougher benchmark. On BRISC, Brain V3s scored **38.98%** box mAP50–95 against **72.30%** published for Bezier-YOLO-l. Brain V2 reached **97.30%** classification accuracy against **99.20%** published for EfficientNet-B0. We found exact training matches for 216 detector test images and 638 classifier test images. On BVH, classifier accuracy fell to **25.43%** against **28.64%** for ResNet50. These results leave performance on new patients an open question.

## Get the research version

The original prototype lives on main. For the models, evaluation scripts and CT tools, clone the development branch.

~~~sh
git clone --branch codex/overnight-medai-chiron-upgrade https://github.com/mrk14394/MedAI.git
~~~

Research software only. Clinical use requires further validation.

---

## ภาษาไทย

MedAI เริ่มจากคำถามว่า ถ้าโมเดลหาตำแหน่งกระดูกหักเจอแล้ว มันวางกรอบได้ตรงแค่ไหน

บนภาพเอกซเรย์ข้อมือเด็ก 3,775 ภาพ **Wrist V4 ทำคะแนน mAP50 ได้ 89.29%** นำ YOLOv10-L อยู่ 8.93 จุด แต่เมื่อเพิ่มความเข้มงวดเรื่องกรอบให้ตรงกับตำแหน่งที่ผู้เชี่ยวชาญระบุ คะแนน mAP50–95 ของเราตามอยู่ 5.82 จุด นี่คือส่วนที่อยากพัฒนาต่อ

ฝั่ง MRI สมอง เราใช้ ResNet18 จำแนกภาพแต่ละสไลซ์ ใช้ YOLO ระบุตำแหน่งก้อน และใช้ Grad-CAM ดูว่าบริเวณไหนมีผลต่อคำทำนาย ส่วนการลากขอบรอยโรคระดับพิกเซลยังอยู่ในแผนวิจัย

ผลบน BRISC และชุดทดสอบข้อมือมีภาพซ้ำกับข้อมูลฝึกตามรายละเอียดด้านบน จึงยังสรุปจากคะแนนเหล่านี้ไม่ได้ว่าโมเดลจะทำได้ดีแค่ไหนกับผู้ป่วยรายใหม่ [อ่านผลเปรียบเทียบและวิธีตรวจภาพซ้ำ](https://github.com/mrk14394/MedAI/tree/01b90fde8d86067fafcd029b7622825fe7b766fd/docs/benchmarks/20261214)

ส่วนงานสามมิติ เราเตรียมระบบรับ CT เข่า วัดระยะจากจุดที่ผู้ใช้เลือก และส่งออกโมเดลสำหรับ AR กับการพิมพ์ 3 มิติไว้แล้ว ตอนนี้ทดสอบด้วยข้อมูลจำลอง ส่วน[เดโมบนมือถือ](https://medai-tibia-ar-demo.vercel.app/) ใช้โมเดลกระดูกเพื่อการสอน

โครงการนี้ใช้เพื่อการวิจัย ยังต้องผ่านการตรวจสอบเพิ่มเติมก่อนใช้ทางคลินิก
