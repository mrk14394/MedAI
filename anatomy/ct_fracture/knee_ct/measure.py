"""Measure points chosen on the CT in DICOM patient space."""

import json

import numpy as np


def measure(image, path, case_key):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("case_geometry_key") != case_key or data.get("coordinate_system") != "LPS-mm":
        raise ValueError("Landmarks must match this case and use LPS millimeters.")
    if data.get("reviewed") is not True:
        raise ValueError("Review and record the landmarks before calculating measurements.")

    def point(value):
        p = np.asarray(value, dtype=float)
        if p.shape != (3,) or not np.isfinite(p).all():
            raise ValueError("Expected a finite point [L, P, S] in mm.")
        voxel = np.asarray(image.TransformPhysicalPointToContinuousIndex(tuple(p)))
        if np.any(voxel < -0.5) or np.any(voxel > np.asarray(image.GetSize()) - 0.5):
            raise ValueError("An annotation lies outside the CT field of view.")
        return p

    measurements = {}
    if entry := data.get("gap"):
        first, second = (point(value) for value in entry["points_lps_mm"])
        measurements["gap_point_to_point_mm"] = float(np.linalg.norm(second - first))
    if entry := data.get("depression"):
        a, b, c = (point(value) for value in entry["reference_plane_lps_mm"])
        p = point(entry["depressed_point_lps_mm"])
        normal = np.cross(b - a, c - a)
        length = np.linalg.norm(normal)
        if length < 1e-6:
            raise ValueError("The reference plane requires three non-collinear points.")
        measurements["depression_perpendicular_mm"] = abs(float((p - a) @ (normal / length)))
    if not measurements:
        raise ValueError("Provide a gap or depression annotation.")
    return {
        "case_geometry_key": case_key,
        "method": "manual landmark measurements in LPS-mm",
        "landmarks": {key: data[key] for key in ("gap", "depression") if key in data},
        "measurements": measurements,
    }
