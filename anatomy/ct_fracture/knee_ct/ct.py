"""Read a single regular, classic CT DICOM series in patient coordinates."""

from collections import defaultdict

import numpy as np
import pydicom
from pydicom.errors import InvalidDicomError
import SimpleITK as sitk


def list_series(folder):
    groups = defaultdict(list)
    attempted = set()
    # A DICOMDIR is an index. Read the referenced instances as individual files.
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name.upper() == "DICOMDIR":
            continue
        try:
            ds = pydicom.dcmread(path, stop_before_pixels=True)
        except InvalidDicomError:
            continue
        if getattr(ds, "Modality", None) != "CT":
            continue
        uid = str(ds.SeriesInstanceUID)
        if int(getattr(ds, "NumberOfFrames", 1)) != 1 or str(ds.SOPClassUID) != str(pydicom.uid.CTImageStorage):
            attempted.add(uid)
            continue
        image_type = {str(value).upper() for value in getattr(ds, "ImageType", [])}
        if image_type.intersection({"LOCALIZER", "SCOUT", "PROJECTION"}):
            continue
        groups[uid].append((path, ds))
    for uid in attempted:
        if uid in groups:
            raise ValueError("A series mixes classic CT and unsupported CT objects.")
    return dict(groups), attempted


def regular_geometry(items):
    ref = items[0][1]
    orientation = np.asarray(ref.ImageOrientationPatient, dtype=float)
    spacing = np.asarray(ref.PixelSpacing, dtype=float)
    row, col = orientation[:3], orientation[3:]
    if orientation.shape != (6,) or not np.isfinite(orientation).all() or not np.allclose(
        [np.linalg.norm(row), np.linalg.norm(col), row @ col], [1, 1, 0], atol=1e-4
    ):
        raise ValueError("Invalid CT orientation.")
    if spacing.shape != (2,) or not np.isfinite(spacing).all() or np.any(spacing <= 0):
        raise ValueError("Invalid CT pixel spacing.")
    normal = np.cross(row, col)
    normal /= np.linalg.norm(normal)
    for _, ds in items:
        if (ds.Rows, ds.Columns, ds.StudyInstanceUID, ds.FrameOfReferenceUID) != (
            ref.Rows, ref.Columns, ref.StudyInstanceUID, ref.FrameOfReferenceUID
        ):
            raise ValueError("Mixed CT dimensions, study, or frame of reference.")
        if not np.allclose(ds.ImageOrientationPatient, orientation, atol=1e-4, rtol=0):
            raise ValueError("Slice orientation changes within the series.")
        if not np.allclose(ds.PixelSpacing, spacing, atol=1e-5, rtol=0):
            raise ValueError("Pixel spacing changes within the series.")
    if len({str(ds.SOPInstanceUID) for _, ds in items}) != len(items):
        raise ValueError("Duplicate CT instances.")
    positions = np.asarray([ds.ImagePositionPatient for _, ds in items], dtype=float)
    if positions.shape != (len(items), 3) or not np.isfinite(positions).all():
        raise ValueError("Invalid slice positions.")
    projected = positions @ normal
    order = np.argsort(projected)
    ordered_pos = positions[order]
    intervals = np.diff(projected[order])
    if len(intervals) == 0 or np.any(intervals <= 0.01):
        raise ValueError("A volume requires multiple slices at distinct positions.")
    step = float(np.median(intervals))
    if not np.allclose(intervals, step, atol=0.05, rtol=0.01):
        raise ValueError("Nonuniform spacing or missing slices. Export a regular CT reconstruction.")
    offsets = ordered_pos - ordered_pos[0]
    if not np.allclose(offsets, np.arange(len(items))[:, None] * step * normal, atol=0.1, rtol=0):
        raise ValueError("Slice offsets are incompatible with a regular orthogonal volume.")
    direction = np.column_stack((row, col, normal))
    return order, ordered_pos[0], (spacing[1], spacing[0], step), direction


def read_ct(items):
    order, origin, spacing, direction = regular_geometry(items)
    ref = items[0][1]
    array = np.empty((len(items), ref.Rows, ref.Columns), dtype=np.float32)
    for z, index in enumerate(order):
        ds = pydicom.dcmread(items[index][0])
        if str(getattr(ds, "RescaleType", "HU")).strip().upper() != "HU":
            raise ValueError("The original series must provide CT intensities in Hounsfield units.")
        if "RescaleSlope" not in ds or "RescaleIntercept" not in ds:
            raise ValueError("CT intensity calibration is missing.")
        slope, intercept = float(ds.RescaleSlope), float(ds.RescaleIntercept)
        if not np.isfinite([slope, intercept]).all() or slope <= 0:
            raise ValueError("Invalid CT intensity calibration.")
        try:
            pixels = ds.pixel_array
        except Exception as error:
            raise ValueError(f"Cannot decode CT slice {z + 1}. Install pydicom[pixeldata] or export uncompressed DICOM.") from error
        if pixels.shape != array.shape[1:]:
            raise ValueError("Unexpected CT pixel dimensions.")
        array[z] = pixels.astype(np.float32) * slope + intercept
    image = sitk.GetImageFromArray(array)
    image.SetOrigin(tuple(origin))
    image.SetSpacing(tuple(spacing))
    image.SetDirection(tuple(direction.ravel()))
    return image
