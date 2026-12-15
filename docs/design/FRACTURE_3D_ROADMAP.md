# MedAI 3D Fracture Reconstruction Roadmap

MedAI plans to reconstruct patient-specific bone and fracture fragments from medical images. The resulting model would let a reviewer rotate the bone, isolate fragments, inspect cross-sections, and see fracture measurements in millimeters. The workflow would also provide an augmented-reality (AR) view on a physical surface and a scale-checked file for 3D printing.

[Thai version / ฉบับภาษาไทย](#ฉบับภาษาไทย) · [Current 2D benchmark](../benchmarks/20261214/)

| Milestone | Planned deliverable | Verification |
|---|---|---|
| 1. CT series import and volume reconstruction | Load all slices from a single CT DICOM series. Reconstruct the volume using image position, orientation, and spacing in patient coordinates. Display axial, coronal, and sagittal views. | Check series integrity, orientation, spacing, and scale against a reference viewer or phantom. |
| 2. Bone and fracture-fragment segmentation | Generate editable voxel masks and 3D surfaces for the bone and identifiable fragments. Allow each fragment to be isolated and mapped back to its source slices. | Compare segmentations with expert annotations and measure surface error and fragment identification. |
| 3. Fracture measurements | Report fracture gap width, articular depression where applicable, and fragment displacement in millimeters. Record the landmarks, measurement plane and direction, and source images for each value. | Compare each measurement with expert readings on held-out CT studies. Report errors and the proportion of cases where each measurement can be made. |
| 4. Interactive 3D and AR | Render the same validated mesh in a 3D viewer and as a movable AR object on a tabletop. Preserve physical scale and allow users to rotate the model, isolate fragments, and view measurement landmarks. | Check axis orientation, scale, and landmark placement in both viewers. |
| 5. 3D printing | Export the verified mesh as STL with documented millimeter dimensions. Produce a 1:1 test print. | Reimport the mesh, check dimensions and printability, then compare the physical print with the digital reference. |

CT DICOM is the starting point for reconstructing and measuring fracture geometry. Reconstruction from multiple 2D radiographs is a later research objective. It will start with calibrated views of the same case and use paired CT to measure how well the reconstruction recovers fracture surfaces and dimensions, including the limits imposed by projection overlap. [DICOM Image Plane Module](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.7.6.2.html) · [Research on fracture reconstruction from biplanar radiographs](https://doi.org/10.1038/s41598-023-27607-2)

The milestones describe planned research capabilities. The first demonstration will follow one de-identified CT study from volume import through segmentation, measurement, AR viewing, and a scale-checked print. [3D Slicer export documentation](https://slicer.readthedocs.io/en/latest/user_guide/data_loading_and_saving.html) · [RSNA medical 3D printing guidelines](https://doi.org/10.1186/s41205-018-0030-y)

## ฉบับภาษาไทย

### แผนพัฒนาการสร้างแบบจำลองกระดูกหักสามมิติของ MedAI

MedAI วางแผนสร้างแบบจำลองกระดูกและชิ้นกระดูกหักเฉพาะรายจากภาพทางการแพทย์ ผู้ทบทวนจะสามารถหมุนแบบจำลอง แยกดูชิ้นกระดูก เปิดดูภาพตัด และดูขนาดรอยหักเป็นมิลลิเมตร รวมถึงวางแบบจำลองให้ดูบนโต๊ะผ่าน AR และส่งออกไฟล์ที่ตรวจสอบมาตราส่วนแล้วสำหรับพิมพ์สามมิติ

| ระยะ | สิ่งที่จะพัฒนา | วิธีตรวจสอบ |
|---|---|---|
| 1. อ่านชุดภาพ CT และสร้างปริมาตรสามมิติ | นำเข้าภาพจากชุด CT DICOM เดียวกัน สร้างปริมาตรตามตำแหน่ง แนววาง และระยะห่างในพิกัดผู้ป่วย แล้วแสดงภาพตัดทั้งสามระนาบ | ตรวจความครบถ้วนของชุดภาพ การวางแนว ระยะห่าง และมาตราส่วนกับโปรแกรมอ้างอิงหรือวัตถุทดสอบ |
| 2. แบ่งขอบเขตกระดูกและชิ้นกระดูกหัก | สร้าง mask ระดับวอกเซลที่แก้ไขได้และพื้นผิวสามมิติสำหรับกระดูกกับชิ้นที่แยกได้ เปิดดูแต่ละชิ้นและย้อนกลับไปยังภาพตัดต้นฉบับได้ | เทียบกับป้ายกำกับของผู้เชี่ยวชาญ วัดความคลาดเคลื่อนของพื้นผิวและการระบุชิ้นกระดูก |
| 3. วัดขนาดรอยหัก | วัดความกว้างของช่องรอยหัก ความลึกของรอยยุบของผิวข้อเมื่อใช้ได้ และระยะเคลื่อนของชิ้นกระดูกเป็นมิลลิเมตร บันทึกจุดอ้างอิง ระนาบ ทิศทาง และภาพต้นทางของแต่ละค่า | เทียบกับค่าที่ผู้เชี่ยวชาญวัดบนชุด CT ที่กันไว้ รายงานความคลาดเคลื่อนและสัดส่วนกรณีที่วัดค่าได้ |
| 4. แสดงผลสามมิติและ AR | ใช้แบบจำลองเดียวกันในโปรแกรมดูภาพสามมิติและ AR ที่วางบนโต๊ะได้ หมุน แยกดูชิ้นกระดูก และแสดงจุดวัดตามมาตราส่วนจริง | ตรวจแนวแกน มาตราส่วน และตำแหน่งจุดวัดทั้งสองระบบ |
| 5. พิมพ์สามมิติ | ส่งออกไฟล์ STL ที่ระบุขนาดเป็นมิลลิเมตร แล้วพิมพ์ชิ้นทดสอบขนาด 1:1 | เปิดไฟล์เพื่อตรวจขนาดและความพร้อมสำหรับพิมพ์ จากนั้นวัดชิ้นงานเทียบกับแบบจำลองดิจิทัล |

แผนเริ่มจาก CT DICOM เพื่อสร้างรูปทรงและวัดขนาดรอยหัก การสร้างแบบจำลองจากภาพเอกซเรย์สองมิติหลายมุมเป็นงานวิจัยระยะถัดไป โดยใช้ภาพของผู้ป่วยรายเดียวกันที่ทราบเรขาคณิตการถ่าย และมี CT ของรายนั้นเป็นค่าอ้างอิงสำหรับประเมินพื้นผิว ขนาดรอยหัก และข้อจำกัดเมื่อโครงสร้างในภาพซ้อนทับกัน [มาตรฐาน DICOM Image Plane](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.7.6.2.html) · [งานวิจัยการสร้างแบบจำลองจากภาพเอกซเรย์สองมุม](https://doi.org/10.1038/s41598-023-27607-2)

เป้าหมายการสาธิตครั้งแรกคือใช้ CT ที่นำข้อมูลระบุตัวตนออกแล้วหนึ่งชุด ตั้งแต่นำเข้าภาพ แบ่งขอบเขต วัดขนาด แสดงใน AR จนถึงพิมพ์ชิ้นงานที่ตรวจมาตราส่วนแล้ว [เอกสารการส่งออกไฟล์ของ 3D Slicer](https://slicer.readthedocs.io/en/latest/user_guide/data_loading_and_saving.html) · [แนวทางการพิมพ์สามมิติทางการแพทย์ของ RSNA](https://doi.org/10.1186/s41205-018-0030-y)
