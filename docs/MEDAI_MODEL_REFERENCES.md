# MedAI External Model References

References for research and evaluation. Each entry records the upstream project and the MedAI task for which it may be relevant.

| Project | Upstream scope | Relevance to MedAI | Source |
|---|---|---|---|
| ExpertOpsAI MedicalModelLibrary | Curated directory of healthcare AI projects and model links. | Identify candidate models and verify their documentation, checkpoints, training data, and terms at the original source. | [Repository](https://github.com/ExpertOpsAI/MedicalModelLibrary) |
| Tencent MedicalNet / Med3D | Pretrained 3D ResNet encoders and PyTorch transfer-learning examples for volumetric medical images. | Candidate encoder initialization for future CT volume segmentation. Fracture-fragment segmentation would require annotations for the target anatomy and evaluation on a patient-level split. | [Repository](https://github.com/Tencent/MedicalNet) · [Med3D paper](https://arxiv.org/abs/1904.00625) |
| Google Research Vision Transformer | ViT implementation and pretrained vision checkpoints for image classification and transfer learning. | Candidate backbone for 2D MRI-slice or radiograph classification comparisons, evaluated against the existing classifier on the same cohort. | [Repository](https://github.com/google-research/vision_transformer) · [ViT paper](https://arxiv.org/abs/2010.11929) |
| Stanford CheXbert | BERT-based extraction of observation labels from chest radiology report text. | Candidate report-labeling tool for chest X-ray research where the image and report are paired. Compare its output against reviewed report labels before using it for supervision. | [Repository](https://github.com/stanfordmlgroup/CheXbert) · [CheXbert paper](https://aclanthology.org/2020.emnlp-main.117/) |

## ภาษาไทย

- **MedicalModelLibrary** ใช้ค้นรายชื่อโมเดลเพื่อกลับไปตรวจเอกสาร น้ำหนัก และเงื่อนไขที่ต้นทาง
- **MedicalNet** เป็นตัวเลือกสำหรับเริ่มฝึกโมเดลจาก CT ทั้งปริมาตร งานแยกชิ้นกระดูกหักยังต้องมี label เฉพาะงานและการทดสอบที่แยกตามผู้ป่วย
- **Vision Transformer** เป็นตัวเลือกสำหรับเทียบโมเดลจำแนกภาพสองมิติ เช่น MRI สมองหรือภาพเอกซเรย์ โดยใช้ชุดประเมินเดียวกับโมเดลเดิม
- **CheXbert** ใช้สร้างป้ายกำกับจากข้อความรายงานรังสีทรวงอก สำหรับงานที่มีรายงานจับคู่กับภาพ
