"""Prepare CT for annotation and export reviewed fractures."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile

import numpy as np
import SimpleITK as sitk

from .ct import list_series, read_ct, regular_geometry
from .measure import measure


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def ct_details(image):
    geometry = {
        "coordinate_system": "LPS-mm", "size_xyz": image.GetSize(),
        "spacing_xyz_mm": image.GetSpacing(), "origin_lps_mm": image.GetOrigin(),
        "direction": image.GetDirection(),
    }
    digest = sha256(json.dumps(geometry, sort_keys=True).encode())
    digest.update(np.asarray(sitk.GetArrayViewFromImage(image), dtype="<f4", order="C"))
    return geometry | {"case_geometry_key": digest.hexdigest()}


def prepare(args, output):
    series, unsupported = list_series(args.input)
    if args.series is not None and args.series in series:
        items = series[args.series]
    elif args.series is None and len(series) == 1 and not unsupported:
        items, = series.values()
    else:
        raise ValueError("Use inspect and select one supported CT series with --series.")
    if any(str(getattr(ds, "BurnedInAnnotation", "")).upper() == "YES" for _, ds in items):
        raise ValueError("The CT series reports burned-in annotations. Use an approved de-identified export.")
    image = read_ct(items)
    sitk.WriteImage(image, str(output / "ct.nrrd"), useCompression=True)
    details = ct_details(sitk.ReadImage(str(output / "ct.nrrd")))
    write_json(output / "case.json", details)
    write_json(output / "landmarks.template.json", {
        "case_geometry_key": details["case_geometry_key"],
        "coordinate_system": "LPS-mm", "reviewed": False,
        "gap": {"points_lps_mm": [None, None]},
        "depression": {"reference_plane_lps_mm": [None, None, None], "depressed_point_lps_mm": None},
    })


def finalize(args, output):
    image = sitk.ReadImage(str(args.case / "ct.nrrd"))
    recorded = json.loads((args.case / "case.json").read_text(encoding="utf-8"))
    key = ct_details(image)["case_geometry_key"]
    if key != recorded["case_geometry_key"] or key != args.case_key:
        raise ValueError("The CT, receipt, and supplied case key must match.")
    report = {"case_geometry_key": key, "scope": "research, annotations supplied by the operator"}
    if args.landmarks:
        report["measurement"] = measure(image, args.landmarks, key)
    if args.labels:
        from .surfaces import export_meshes, load_labels

        report["mesh"] = export_meshes(image, load_labels(image, args.labels), output, make_usdz=args.usdz)
        (output / "index.html").write_text(viewer_html(args.usdz), encoding="utf-8")
    write_json(output / "report.json", report)


def viewer_html(usdz):
    ios_src = 'ios-src="fracture-ar.usdz"' if usdz else ""
    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MedAI CT fracture review</title>
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.3.1/model-viewer.min.js"></script>
<style>
body {{ margin: 0; background: #f3f2ed; color: #172620; font-family: system-ui; }}
main {{ max-width: 1000px; margin: auto; padding: 18px; }}
model-viewer {{ width: 100%; height: 70vh; background: #d8e2db; border-radius: 12px; }}
</style>
<main>
<h1>CT fracture review</h1>
<model-viewer src="fracture-ar.glb" {ios_src} alt="CT-derived fracture fragments"
 camera-controls touch-action="pan-y" ar ar-modes="webxr scene-viewer quick-look" ar-scale="fixed"></model-viewer>
<p><a href="fracture-print-mm.stl" download>Download print STL (millimeters)</a></p>
</main>
</html>
"""


def inspect(folder):
    series, unsupported = list_series(folder)
    result = []
    for uid, items in series.items():
        entry = {"series": uid, "slices": len(items)}
        try:
            _, _, spacing, _ = regular_geometry(items)
            entry["spacing_xyz_mm"] = list(spacing)
        except (ValueError, AttributeError, TypeError) as error:
            entry["issue"] = str(error)
        result.append(entry)
    for uid in sorted(unsupported):
        result.append({"series": uid, "issue": "Unsupported CT storage type, including enhanced multiframe."})
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    look = commands.add_parser("inspect")
    look.add_argument("input", type=Path)
    prep = commands.add_parser("prepare")
    prep.add_argument("input", type=Path)
    prep.add_argument("output", type=Path)
    prep.add_argument("--series")
    finish = commands.add_parser("export")
    finish.add_argument("case", type=Path)
    finish.add_argument("output", type=Path)
    finish.add_argument("--case-key", required=True)
    finish.add_argument("--labels", type=Path)
    finish.add_argument("--landmarks", type=Path)
    finish.add_argument("--usdz", action="store_true")
    args = parser.parse_args()
    try:
        if args.command in ("inspect", "prepare") and not args.input.is_dir():
            raise ValueError("Provide a directory containing the extracted DICOM series.")
        if args.command == "inspect":
            inspect(args.input)
            return
        if args.command == "export" and not (args.labels or args.landmarks):
            raise ValueError("Supply a reviewed label map and/or measurement landmarks.")
        if args.command == "export" and args.usdz and not args.labels:
            raise ValueError("USDZ requires a fragment label map.")
        target = args.output.resolve()
        if target.exists():
            raise ValueError("Choose a new output directory.")
        if args.command == "prepare" and target.is_relative_to(args.input.resolve()):
            raise ValueError("Keep outputs outside the source DICOM directory.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent, prefix=".ct-") as scratch:
            work = Path(scratch) / "result"
            work.mkdir()
            if args.command == "prepare":
                prepare(args, work)
            else:
                finalize(args, work)
            work.rename(target)
        print(target)
    except (AttributeError, ImportError, KeyError, OSError, RuntimeError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
