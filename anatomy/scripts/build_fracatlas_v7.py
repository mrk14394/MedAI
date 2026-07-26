"""Build a traceable YOLO fracture-localization baseline from FracAtlas v7."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "datasets/raw/fracatlas-v7/extracted/FracAtlas"
DEFAULT_TARGET = ROOT / "datasets/fracatlas_v7_yolo"
SPLITS = ("train", "val", "test")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_derived(source: Path, target: Path) -> None:
    """Copy into the derived dataset so validators cannot mutate raw intake."""
    shutil.copy2(source, target)


def validate_jpeg(path: Path) -> str | None:
    """Return an exclusion reason, or None when the JPEG fully decodes."""
    from PIL import Image

    try:
        with path.open("rb") as handle:
            header = handle.read(2)
            handle.seek(-2, 2)
            trailer = handle.read(2)
        if header != b"\xff\xd8":
            return "missing_jpeg_soi"
        if trailer != b"\xff\xd9":
            return "missing_jpeg_eoi"
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
    except Exception as exc:
        return f"decode_error:{type(exc).__name__}"
    return None


def deterministic_split(group_key: str) -> str:
    bucket = int(hashlib.sha256(group_key.encode("utf-8")).hexdigest()[:8], 16) % 100
    return "train" if bucket < 70 else ("val" if bucket < 85 else "test")


def read_ids(path: Path) -> set[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return {row["image_id"] for row in csv.DictReader(handle)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    args = parser.parse_args()
    source, target = args.source.resolve(), args.target.resolve()
    if target.exists():
        raise FileExistsError(f"target already exists; preserve it or remove explicitly: {target}")

    metadata_path = source / "dataset.csv"
    if not metadata_path.is_file():
        raise FileNotFoundError(metadata_path)
    official = {
        "train": read_ids(source / "Utilities/Fracture Split/train.csv"),
        "val": read_ids(source / "Utilities/Fracture Split/valid.csv"),
        "test": read_ids(source / "Utilities/Fracture Split/test.csv"),
    }
    official_union = set().union(*official.values())
    if sum(map(len, official.values())) != len(official_union):
        raise RuntimeError("official fractured split contains overlapping image IDs")

    with metadata_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 4083:
        raise RuntimeError(f"expected 4,083 metadata rows, received {len(rows)}")

    plan: list[dict] = []
    excluded: list[dict[str, str]] = []
    hash_split: dict[str, str] = {}
    for row in rows:
        image_id = row["image_id"]
        image_folder = "Fractured" if row["fractured"] == "1" else "Non_fractured"
        image_path = source / "images" / image_folder / image_id
        label_path = source / "Annotations/YOLO" / f"{Path(image_id).stem}.txt"
        if not image_path.is_file() or not label_path.is_file():
            raise FileNotFoundError(f"missing image/label pair: {image_id}")
        exclusion_reason = validate_jpeg(image_path)
        if exclusion_reason:
            excluded.append(
                {
                    "image_id": image_id,
                    "fractured": row["fractured"],
                    "reason": exclusion_reason,
                }
            )
            continue
        digest = file_sha256(image_path)
        if row["fractured"] == "1":
            matches = [split for split in SPLITS if image_id in official[split]]
            if len(matches) != 1:
                raise RuntimeError(f"fractured image missing/duplicated in official split: {image_id}")
            split = matches[0]
        else:
            split = hash_split.setdefault(digest, deterministic_split(digest))
        prior = hash_split.setdefault(digest, split)
        if prior != split:
            raise RuntimeError(f"exact duplicate crosses splits: {image_id}")
        plan.append({**row, "image_path": image_path, "label_path": label_path, "sha256": digest, "split": split})

    for split in SPLITS:
        (target / f"images/{split}").mkdir(parents=True, exist_ok=False)
        (target / f"labels/{split}").mkdir(parents=True, exist_ok=False)
    for item in plan:
        split = item["split"]
        copy_derived(item["image_path"], target / f"images/{split}" / item["image_id"])
        copy_derived(item["label_path"], target / f"labels/{split}" / f"{Path(item['image_id']).stem}.txt")

    split_counts = Counter(item["split"] for item in plan)
    fracture_counts = Counter((item["split"], item["fractured"]) for item in plan)
    hashes_by_split = {
        split: {item["sha256"] for item in plan if item["split"] == split} for split in SPLITS
    }
    overlap = {
        "train_val": len(hashes_by_split["train"] & hashes_by_split["val"]),
        "train_test": len(hashes_by_split["train"] & hashes_by_split["test"]),
        "val_test": len(hashes_by_split["val"] & hashes_by_split["test"]),
    }
    if any(overlap.values()):
        raise RuntimeError(f"exact duplicate overlap remains: {overlap}")

    yaml_text = (
        f"path: {target.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: fracture\n"
    )
    (target / "data.yaml").write_text(yaml_text, encoding="utf-8")
    provenance = {
        "schema_version": 1,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "source": "FracAtlas",
        "source_version": 7,
        "source_doi": "10.6084/m9.figshare.22363012.v7",
        "license": "CC BY 4.0",
        "source_archive_sha256": "b67ec2d290a022b3dcf47f78e9a37f7edcc80592c0571f439355bf00bd9f0e23",
        "class_mapping": {"0": "fracture"},
        "split_method": {
            "fractured": "publisher-supplied train/valid/test CSV",
            "non_fractured": "deterministic SHA-256 group split 70/15/15",
            "exact_duplicate_grouping": True,
            "patient_grouping": False,
        },
        "image_integrity": {
            "policy": "exclude files missing JPEG SOI/EOI or failing full Pillow decode; never mutate raw intake",
            "source_rows": len(rows),
            "included_images": len(plan),
            "excluded_images": len(excluded),
            "excluded_fractured": sum(item["fractured"] == "1" for item in excluded),
        },
        "counts": {
            split: {
                "images": split_counts[split],
                "fractured": fracture_counts[(split, "1")],
                "non_fractured": fracture_counts[(split, "0")],
            }
            for split in SPLITS
        },
        "exact_hash_overlap": overlap,
        "hard_limitations": [
            "Source metadata does not expose patient/study group IDs; patient-level separation cannot be proven.",
            "Multi-view images may originate from one examination and can cross splits.",
            "This build is an engineering baseline and cannot support a clinical-performance claim.",
        ],
    }
    (target / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (target / "excluded_images.json").write_text(
        json.dumps(excluded, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(provenance, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
