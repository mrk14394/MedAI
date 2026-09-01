"""Build a leakage-audited FracAtlas + GRAZ fracture training candidate.

The builder preserves each publisher/source split, materializes only train and
validation files through hardlinks, and keeps both source test cohorts outside
the training dataset. GRAZ records are selected from the already group-isolated
Wrist v6 build so every known GRAZ patient remains in exactly one split.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[2]
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
GRAZ_IDENTITY_PATTERN = re.compile(r"^graz_patient:(?P<patient>\d+)$", re.IGNORECASE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fracatlas",
        type=Path,
        default=ROOT / "datasets/fracatlas_v7_yolo",
    )
    parser.add_argument(
        "--graz",
        type=Path,
        default=ROOT / "datasets/wrist_merged_v6_group_clean",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "datasets/anatomy_multisource_v9_yolo",
    )
    parser.add_argument(
        "--skip-content-hash-audit",
        action="store_true",
        help="Skip the slow exact-content overlap audit (not recommended).",
    )
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    return sorted(
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def validate_label(label: Path) -> int:
    if not label.is_file():
        raise FileNotFoundError(label)
    count = 0
    for line_number, raw in enumerate(label.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        tokens = raw.split()
        if len(tokens) != 5:
            raise ValueError(f"{label}:{line_number}: expected five YOLO fields")
        class_id, cx, cy, width, height = (float(token) for token in tokens)
        if int(class_id) != 0:
            raise ValueError(f"{label}:{line_number}: expected fracture class 0")
        if not all(0.0 <= value <= 1.0 for value in (cx, cy, width, height)):
            raise ValueError(f"{label}:{line_number}: normalized box is outside [0, 1]")
        if width <= 0.0 or height <= 0.0:
            raise ValueError(f"{label}:{line_number}: box width/height must be positive")
        count += 1
    return count


def source_records(fracatlas: Path, graz: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    frac_split_dirs = {"train": "train", "valid": "val", "test": "test"}
    for split, folder in frac_split_dirs.items():
        image_dir = fracatlas / "images" / folder
        label_dir = fracatlas / "labels" / folder
        for image in image_files(image_dir):
            label = label_dir / f"{image.stem}.txt"
            records.append(
                {
                    "source": "fracatlas-v7",
                    "split": split,
                    "group_id": None,
                    "image": image,
                    "label": label,
                    "instances": validate_label(label),
                }
            )

    provenance_path = graz / "provenance_manifest.json"
    if not provenance_path.is_file():
        raise FileNotFoundError(provenance_path)
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    for row in provenance:
        match = GRAZ_IDENTITY_PATTERN.match(str(row.get("source_identity", "")))
        if not match:
            continue
        split = str(row["assigned_split"])
        if split not in {"train", "valid", "test"}:
            raise ValueError(f"unsupported GRAZ split in provenance: {split}")
        image = graz / Path(str(row["output_image"]))
        label = graz / Path(str(row["output_label"]))
        records.append(
            {
                "source": "grazpedwri-dx",
                "split": split,
                "group_id": match.group("patient"),
                "image": image,
                "label": label,
                "instances": validate_label(label),
                "sha256": str(row["sha256"]),
            }
        )
    return records


def validate_graz_patient_isolation(records: Iterable[dict[str, object]]) -> dict[str, int]:
    by_patient: dict[str, set[str]] = defaultdict(set)
    for record in records:
        if record["source"] == "grazpedwri-dx":
            by_patient[str(record["group_id"])].add(str(record["split"]))
    overlapping = {patient: splits for patient, splits in by_patient.items() if len(splits) > 1}
    if overlapping:
        sample = dict(list(overlapping.items())[:10])
        raise ValueError(f"GRAZ patient leakage detected: {sample}")
    return {
        "patients": len(by_patient),
        "cross_split_patients": len(overlapping),
    }


def content_overlap_audit(records: list[dict[str, object]]) -> dict[str, object]:
    hashes: dict[str, list[dict[str, object]]] = defaultdict(list)
    for index, record in enumerate(records, 1):
        image = Path(record["image"])
        digest = str(record.get("sha256") or file_sha256(image))
        record["sha256"] = digest
        hashes[digest].append(record)
        if index % 1000 == 0:
            print(f"[hash audit] {index}/{len(records)} images")

    cross_split: list[dict[str, object]] = []
    for digest, members in hashes.items():
        splits = sorted({str(item["split"]) for item in members})
        if len(splits) > 1:
            cross_split.append(
                {
                    "sha256": digest,
                    "splits": splits,
                    "files": [str(item["image"]) for item in members],
                }
            )
    if cross_split:
        raise ValueError(
            f"Exact-content leakage detected across source splits: {cross_split[:3]}"
        )
    return {
        "files_hashed": len(records),
        "unique_hashes": len(hashes),
        "cross_split_hashes": 0,
    }


def materialize(records: Iterable[dict[str, object]], output: Path) -> tuple[Counter, list[dict[str, object]]]:
    counts: Counter = Counter()
    manifest: list[dict[str, object]] = []
    for record in records:
        split = str(record["split"])
        if split == "test":
            continue
        image = Path(record["image"])
        label = Path(record["label"])
        prefix = "fracatlas" if record["source"] == "fracatlas-v7" else "graz"
        bare_stem = image.stem[5:] if prefix == "graz" and image.stem.lower().startswith("graz_") else image.stem
        destination_stem = f"{prefix}_{bare_stem}"
        destination_image = output / split / "images" / f"{destination_stem}{image.suffix.lower()}"
        destination_label = output / split / "labels" / f"{destination_stem}.txt"
        if destination_image.exists() or destination_label.exists():
            raise FileExistsError(f"destination collision: {destination_stem}")
        os.link(image, destination_image)
        os.link(label, destination_label)
        counts[f"{split}_images"] += 1
        counts[f"{split}_instances"] += int(record["instances"])
        counts[f"{split}_{record['source']}"] += 1
        manifest.append(
            {
                "destination_image": destination_image.relative_to(output).as_posix(),
                "destination_label": destination_label.relative_to(output).as_posix(),
                "source": record["source"],
                "source_split": split,
                "source_image": str(image),
                "source_label": str(label),
                "group_id": record["group_id"],
                "instances": record["instances"],
                "sha256": record.get("sha256"),
            }
        )
    return counts, manifest


def main() -> None:
    args = parse_args()
    fracatlas = args.fracatlas.resolve()
    graz = args.graz.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to overwrite dataset: {output}")

    frac_provenance_path = fracatlas / "provenance.json"
    graz_audit_path = graz / "audit_summary.json"
    if not frac_provenance_path.is_file() or not graz_audit_path.is_file():
        raise FileNotFoundError("source provenance/audit files are required")
    frac_provenance = json.loads(frac_provenance_path.read_text(encoding="utf-8"))
    graz_audit = json.loads(graz_audit_path.read_text(encoding="utf-8"))
    if int(graz_audit.get("cross_split_identity_groups_after", -1)) != 0:
        raise ValueError("GRAZ source fails its group-isolation gate")

    records = source_records(fracatlas, graz)
    patient_audit = validate_graz_patient_isolation(records)
    content_audit: dict[str, object]
    if args.skip_content_hash_audit:
        content_audit = {
            "files_hashed": 0,
            "unique_hashes": None,
            "cross_split_hashes": None,
            "status": "explicitly_skipped",
        }
    else:
        content_audit = content_overlap_audit(records)
        content_audit["status"] = "passed"

    for split in ("train", "valid"):
        (output / split / "images").mkdir(parents=True, exist_ok=False)
        (output / split / "labels").mkdir(parents=True, exist_ok=False)
    counts, manifest = materialize(records, output)

    (output / "data.yaml").write_text(
        "\n".join(
            [
                f"path: {output.as_posix()}",
                "train: train/images",
                "val: valid/images",
                "names:",
                "  0: fracture",
                "",
            ]
        ),
        encoding="utf-8",
    )
    with (output / "source_manifest.jsonl").open("w", encoding="utf-8") as handle:
        for row in manifest:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    source_counts = Counter(
        f"{record['source']}:{record['split']}" for record in records
    )
    report = {
        "schema_version": 1,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "research-only multi-source fracture detector candidate",
        "class_mapping": {"0": "fracture"},
        "sources": {
            "fracatlas-v7": {
                "path": str(fracatlas),
                "doi": frac_provenance.get("source_doi"),
                "archive_sha256": frac_provenance.get("source_archive_sha256"),
                "license": "CC BY 4.0",
            },
            "grazpedwri-dx": {
                "path": str(graz),
                "doi": "10.6084/m9.figshare.14825193",
                "license": "CC BY 4.0",
                "source_group_audit": str(graz_audit_path),
            },
        },
        "source_counts": dict(sorted(source_counts.items())),
        "training_materialization": dict(sorted(counts.items())),
        "graz_patient_audit": patient_audit,
        "exact_content_audit": content_audit,
        "test_policy": {
            "materialized_in_candidate": False,
            "fracatlas_test": str(fracatlas / "images/test"),
            "graz_test": str(graz / "test/images"),
            "rule": "Both test cohorts remain frozen and are evaluated once after training completes.",
        },
        "hard_limitations": [
            "FracAtlas does not expose patient/study IDs, so patient isolation cannot be proven for that source.",
            "GRAZPEDWRI-DX is pediatric wrist data and does not validate other body regions.",
            "One fracture class does not represent all musculoskeletal abnormalities.",
            "This candidate must not become active without locked-test and clinician review gates.",
        ],
    }
    (output / "build_audit.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
