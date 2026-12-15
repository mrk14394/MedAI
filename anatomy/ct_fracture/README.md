# MedAI Knee CT Fracture Pipeline

A local research workflow for importing knee CT, using a reviewed label map with a separate ID for each bone fragment, measuring landmarks in patient coordinates, and exporting AR and print assets. Store case outputs in a private directory outside the Git worktree.

## Import

Use Python 3.12 from this directory.

    python -m pip install -r requirements.txt
    python -m pip install usd-core
    python -m knee_ct inspect D:\cases\case01\dicom
    python -m knee_ct prepare D:\cases\case01\dicom D:\cases\case01\prepared --series <series-uid>

OpenUSD is optional for the iOS USDZ export. Extract a DICOM ZIP before importing. Use an existing de-identified preoperative CT covering the proximal tibia and fracture. Select the regular axial bone reconstruction when there are multiple series. Import sorts by physical position and retains direction, spacing, and HU. Enhanced multiframe CT, nonuniform intervals, and sheared stacks require a supported reconstruction first. Check coverage and completeness in a viewer. [DICOM Image Plane Module](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.7.6.2.html)

## Review and export

1. Open **ct.nrrd** in 3D Slicer. In Segment Editor, use the CT as source volume and create one segment per visible fragment. Check the segmentation in all three planes. In Segmentations, export as an integer labelmap with the original CT selected as the **reference volume**. Save as **fragments.nrrd** or **fragments.nii.gz**. The exporter checks alignment and rejects surfaces cut by the CT boundary. [3D Slicer segmentation documentation](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmentations.html)
2. Copy **landmarks.template.json** to **landmarks.json**. Fill the points in **LPS millimeters**. Negate the first two coordinates if copying RAS coordinates from Slicer. For gap width, choose two opposing fracture edges. For depression, choose three points on the reference articular surface and one point on the depressed surface. Remove an unused measurement block and set **reviewed** after checking the landmarks. The results are local to the chosen points and plane. [Quantitative 3D measurements of tibial plateau fractures](https://doi.org/10.1038/s41598-019-50887-6)
3. Pass the key from **case.json** and the annotations for that case. Either annotation input can also be used on its own.

    $case = 'D:\cases\case01\prepared'
    $key = (Get-Content "$case\case.json" -Raw | ConvertFrom-Json).case_geometry_key
    python -m knee_ct export $case D:\cases\case01\export --case-key $key --labels D:\cases\case01\fragments.nrrd --landmarks D:\cases\case01\landmarks.json --usdz

**report.json** records the landmark measurements and mesh bounds. **fracture-ar.glb** and optional **fracture-ar.usdz** preserve scale in meters, with separate colored fragments. **fracture-print-mm.stl** and separate fragment STLs use millimeter coordinates. Confirm dimensions and choose orientation and supports in the slicer. The generated **index.html** can be viewed via a local HTTP server. Use an approved HTTPS host for mobile web AR with case-derived assets, or open the USDZ through Apple Quick Look. [Model Viewer AR documentation](https://modelviewer.dev/examples/augmentedreality/) · [RSNA printing guidance](https://doi.org/10.1186/s41205-018-0030-y)

## Synthetic smoke test

Install the requirements and the optional OpenUSD package, then run from this directory. Use a new output directory.

    python smoke.py D:\cases\synthetic-check

The test generates an oblique CT series with anisotropic spacing. It checks HU conversion and patient coordinates, verifies a 6.05 mm gap and 4.60 mm depression, reopens the GLB, USDZ and STL exports, and checks rejection of a missing slice and a misaligned label map.

## MedicalNet

MedicalNet provides pretrained 3D ResNet encoders and transfer-learning code. A fracture-fragment model needs a task-specific segmentation head and annotated CT. The first demo uses manually reviewed segmentation. To assess MedicalNet, compare encoder initialization against the same architecture trained without it, using patient-separated CTs with fragment annotations. Evaluate fragment instances, surface distance, and errors in clinically reviewed measurements on held-out cases. [Tencent MedicalNet](https://github.com/Tencent/MedicalNet) · [Med3D](https://arxiv.org/abs/1904.00625) · [Tibial plateau CT segmentation study](https://www.mdpi.com/2075-4418/16/20/3325)

## ภาษาไทย

ใช้ CT เข่าก่อนผ่าตัดหนึ่งเคสเป็น DICOM ทั้ง series ที่ลบข้อมูลระบุตัวตนแล้ว ระบบเก็บพิกัดและมาตราส่วนจริงและส่งออก NRRD เพื่อแยกชิ้นกระดูกใน 3D Slicer การวัดใช้จุดที่ทบทวนแล้วเพื่อคำนวณความกว้างระหว่างขอบรอยหักและความลึกตั้งฉากกับระนาบผิวข้ออ้างอิง ส่วน AR และไฟล์พิมพ์ใช้รูปทรงจาก labelmap ของแต่ละชิ้น เดโมแรกใช้ mask ที่ผู้ตรวจแยกด้วยมือ MedicalNet เป็นตัวเลือกสำหรับทดลองฝึกโมเดลเมื่อมีข้อมูลกำกับครบ
