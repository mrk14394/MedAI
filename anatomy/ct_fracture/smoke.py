"""Exercise the CLI with an oblique, anisotropic synthetic CT fixture."""

from pathlib import Path
import json
import shutil
import subprocess
import sys

import numpy as np
import pydicom
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import CTImageStorage, ExplicitVRLittleEndian, generate_uid
from pxr import Usd
import SimpleITK as sitk
import trimesh


root = Path(sys.argv[1]).resolve()
root.mkdir()
dicom = root / "DICOM"
dicom.mkdir()
shape = (24, 46, 48)
spacing = np.array([0.55, 0.8, 1.15])
origin = np.array([40.0, -25.0, 80.0])
c, s = 0.8, 0.6
direction = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
labels = np.zeros(shape, dtype=np.uint8)
labels[5:20, 6:36, 6:18] = 1
labels[5:16, 6:36, 28:40] = 2
volume = np.where(labels, 790, 30).astype("<u2")
uids = [generate_uid() for i in range(3)]


def lps(ijk):
    return (origin + direction @ (np.array(ijk) * spacing)).tolist()


for i in reversed(range(shape[0])):
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = CTImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    target = dicom / f"slice-{shape[0] - i:03d}"
    ds = FileDataset(str(target), {}, file_meta=meta, preamble=b"\x00" * 128)
    ds.Modality = "CT"
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    ds.StudyInstanceUID, ds.SeriesInstanceUID, ds.FrameOfReferenceUID = uids
    ds.Rows, ds.Columns = shape[1:]
    ds.ImageOrientationPatient = list(direction[:, 0]) + list(direction[:, 1])
    ds.ImagePositionPatient = lps([0, 0, i])
    ds.PixelSpacing = [spacing[1], spacing[0]]
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.RescaleSlope = 2
    ds.RescaleIntercept = -1024
    ds.PixelData = volume[i].tobytes()
    ds.save_as(target, enforce_file_format=True)


def run(*args, expected=0):
    result = subprocess.run([sys.executable, "-m", "knee_ct", *map(str, args)], capture_output=True, text=True)
    assert result.returncode == expected, (result.stdout, result.stderr)
    return result.stdout, result.stderr


info, _ = run("inspect", dicom)
assert len(json.loads(info)) == 1
case, export = root / "case", root / "export"
run("prepare", dicom, case)
image = sitk.ReadImage(str(case / "ct.nrrd"))
assert np.allclose(image.GetSpacing(), spacing)
assert np.allclose(image.GetDirection(), direction.ravel())
assert np.allclose(image.TransformIndexToPhysicalPoint((7, 8, 9)), lps([7, 8, 9]))
assert np.array_equal(sitk.GetArrayFromImage(image), volume.astype(float) * 2 - 1024)
key = json.loads((case / "case.json").read_text())["case_geometry_key"]
mask_path = root / "fragments.nrrd"
mask = sitk.GetImageFromArray(labels)
mask.CopyInformation(image)
sitk.WriteImage(mask, str(mask_path))
landmarks = root / "landmarks.json"
landmarks.write_text(json.dumps({
    "coordinate_system": "LPS-mm", "case_geometry_key": key, "reviewed": True,
    "gap": {"points_lps_mm": [lps([17, 16, 13]), lps([28, 16, 13])]},
    "depression": {"reference_plane_lps_mm": [lps([8, 10, 19]), lps([14, 10, 19]), lps([8, 20, 19])],
                   "depressed_point_lps_mm": lps([33, 16, 15])},
}))
run("export", case, export, "--case-key", key, "--labels", mask_path, "--landmarks", landmarks, "--usdz")
report = json.loads((export / "report.json").read_text())
record = report["measurement"]["measurements"]
assert np.isclose(record["gap_point_to_point_mm"], 6.05)
assert np.isclose(record["depression_perpendicular_mm"], 4.60)
scene = trimesh.load(export / "fracture-ar.glb", force="scene")
assert len(scene.geometry) == 2
assert np.isclose(scene.bounds[0, 1], 0)
stl = trimesh.load(export / "fracture-print-mm.stl")
assert stl.is_watertight and len(stl.split()) == 2
assert np.allclose(stl.extents, report["mesh"]["print_extents_mm"], atol=0.0001)
usd = Usd.Stage.Open(str(export / "fracture-ar.usdz"))
assert len([prim for prim in usd.Traverse() if prim.GetTypeName() == "Mesh"]) == 2
mask.SetOrigin((0, 0, 0))
sitk.WriteImage(mask, str(mask_path))
failure = root / "wrong-grid"
_, error = run("export", case, failure, "--case-key", key, "--labels", mask_path, expected=2)
assert "exact CT grid" in error and not failure.exists()
missing = root / "missing"
shutil.copytree(dicom, missing)
(missing / "slice-010").unlink()
_, error = run("prepare", missing, root / "missing-case", expected=2)
assert "Nonuniform spacing" in error
print(json.dumps({"gap_mm": record["gap_point_to_point_mm"], "depression_mm": record["depression_perpendicular_mm"],
                  "fragments": len(scene.geometry), "rejections": ["misaligned labels", "missing CT slice"]}))
