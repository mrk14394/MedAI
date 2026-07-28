"""Build a frozen-split FracAtlas candidate with train-only context crops."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "datasets/fracatlas_v7_yolo"
DEFAULT_TARGET = ROOT / "datasets/fracatlas_v8_context_yolo"
SPLITS = ("train", "val", "test")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_yolo(path: Path) -> list[tuple[int, float, float, float, float]]:
    boxes = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 5:
            raise ValueError(f"{path}:{line_number}: expected 5 fields")
        class_id, x, y, width, height = fields
        box = (int(class_id), float(x), float(y), float(width), float(height))
        if box[0] != 0 or min(box[1:]) <= 0:
            raise ValueError(f"{path}:{line_number}: invalid fracture box {box}")
        boxes.append(box)
    return boxes


def context_crop_window(
    image_width: int,
    image_height: int,
    boxes: list[tuple[int, float, float, float, float]],
    context_scale: float = 5.0,
    minimum_fraction: float = 0.30,
    maximum_fraction: float = 0.75,
) -> tuple[int, int, int, int]:
    """Return a crop containing every box with deterministic surrounding context."""
    if not boxes:
        raise ValueError("context crop requires at least one box")
    x1 = min((x - width / 2) * image_width for _, x, _, width, _ in boxes)
    y1 = min((y - height / 2) * image_height for _, _, y, _, height in boxes)
    x2 = max((x + width / 2) * image_width for _, x, _, width, _ in boxes)
    y2 = max((y + height / 2) * image_height for _, _, y, _, height in boxes)
    union_width = x2 - x1
    union_height = y2 - y1
    crop_width = min(
        image_width,
        max(
            union_width * context_scale,
            image_width * minimum_fraction,
            union_width + 2,
        ),
        image_width * maximum_fraction if union_width <= image_width * maximum_fraction else image_width,
    )
    crop_height = min(
        image_height,
        max(
            union_height * context_scale,
            image_height * minimum_fraction,
            union_height + 2,
        ),
        image_height * maximum_fraction if union_height <= image_height * maximum_fraction else image_height,
    )
    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2
    left = max(0, min(math.floor(center_x - crop_width / 2), math.floor(image_width - crop_width)))
    top = max(0, min(math.floor(center_y - crop_height / 2), math.floor(image_height - crop_height)))
    right = min(image_width, max(math.ceil(left + crop_width), math.ceil(x2)))
    bottom = min(image_height, max(math.ceil(top + crop_height), math.ceil(y2)))
    left = max(0, min(left, math.floor(x1)))
    top = max(0, min(top, math.floor(y1)))
    if not (0 <= left < right <= image_width and 0 <= top < bottom <= image_height):
        raise ValueError(f"invalid crop window {(left, top, right, bottom)}")
    return left, top, right, bottom


def transform_boxes(
    boxes: list[tuple[int, float, float, float, float]],
    image_width: int,
    image_height: int,
    crop: tuple[int, int, int, int],
) -> list[tuple[int, float, float, float, float]]:
    left, top, right, bottom = crop
    crop_width, crop_height = right - left, bottom - top
    transformed = []
    for class_id, x, y, width, height in boxes:
        x1 = max(left, (x - width / 2) * image_width)
        y1 = max(top, (y - height / 2) * image_height)
        x2 = min(right, (x + width / 2) * image_width)
        y2 = min(bottom, (y + height / 2) * image_height)
        if x2 <= x1 or y2 <= y1:
            raise ValueError("crop unexpectedly excludes an annotated fracture")
        new_x = ((x1 + x2) / 2 - left) / crop_width
        new_y = ((y1 + y2) / 2 - top) / crop_height
        new_width = (x2 - x1) / crop_width
        new_height = (y2 - y1) / crop_height
        values = (new_x, new_y, new_width, new_height)
        if min(values) <= 0 or new_x - new_width / 2 < -1e-6 or new_x + new_width / 2 > 1 + 1e-6:
            raise ValueError(f"invalid transformed x coordinates: {values}")
        if new_y - new_height / 2 < -1e-6 or new_y + new_height / 2 > 1 + 1e-6:
            raise ValueError(f"invalid transformed y coordinates: {values}")
        transformed.append((class_id, *values))
    return transformed


def write_yolo(path: Path, boxes: list[tuple[int, float, float, float, float]]) -> None:
    lines = [f"{class_id} {x:.8f} {y:.8f} {width:.8f} {height:.8f}" for class_id, x, y, width, height in boxes]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def copy_original_split(source: Path, target: Path, split: str) -> list[Path]:
    images = sorted((source / "images" / split).glob("*"))
    for image_path in images:
        label_path = source / "labels" / split / f"{image_path.stem}.txt"
        if not label_path.is_file():
            raise FileNotFoundError(label_path)
        shutil.copy2(image_path, target / "images" / split / image_path.name)
        shutil.copy2(label_path, target / "labels" / split / label_path.name)
    return images


def verify_frozen_split(source: Path, target: Path, split: str) -> None:
    for kind in ("images", "labels"):
        source_files = sorted((source / kind / split).glob("*"))
        target_files = sorted((target / kind / split).glob("*"))
        if [path.name for path in source_files] != [path.name for path in target_files]:
            raise RuntimeError(f"{split} {kind} filenames changed")
        for source_path, target_path in zip(source_files, target_files):
            if file_sha256(source_path) != file_sha256(target_path):
                raise RuntimeError(f"frozen {split} artifact changed: {source_path.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET)
    parser.add_argument("--context-scale", type=float, default=5.0)
    args = parser.parse_args()
    source, target = args.source.resolve(), args.target.resolve()
    if target.exists():
        raise FileExistsError(f"target already exists; preserve it or remove explicitly: {target}")
    if not (source / "provenance.json").is_file():
        raise FileNotFoundError(source / "provenance.json")

    for split in SPLITS:
        (target / "images" / split).mkdir(parents=True, exist_ok=False)
        (target / "labels" / split).mkdir(parents=True, exist_ok=False)

    source_images = {split: copy_original_split(source, target, split) for split in SPLITS}
    augmentation_counts = Counter()
    for image_path in source_images["train"]:
        label_path = source / "labels" / "train" / f"{image_path.stem}.txt"
        boxes = parse_yolo(label_path)
        if not boxes:
            continue
        with Image.open(image_path) as raw_image:
            image = ImageOps.exif_transpose(raw_image).convert("RGB")
        crop = context_crop_window(image.width, image.height, boxes, context_scale=args.context_scale)
        transformed = transform_boxes(boxes, image.width, image.height, crop)
        output_stem = f"{image_path.stem}__context"
        image.crop(crop).save(
            target / "images" / "train" / f"{output_stem}.jpg",
            format="JPEG",
            quality=95,
            subsampling=0,
            optimize=True,
        )
        write_yolo(target / "labels" / "train" / f"{output_stem}.txt", transformed)
        augmentation_counts["context_images"] += 1
        augmentation_counts["context_boxes"] += len(transformed)

    verify_frozen_split(source, target, "val")
    verify_frozen_split(source, target, "test")
    yaml_text = (
        f"path: {target.as_posix()}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: fracture\n"
    )
    (target / "data.yaml").write_text(yaml_text, encoding="utf-8")
    parent_provenance = json.loads((source / "provenance.json").read_text(encoding="utf-8"))
    provenance = {
        "schema_version": 1,
        "built_at": datetime.now(timezone.utc).isoformat(),
        "candidate": "fracatlas_v8_context",
        "parent_dataset": str(source),
        "parent_provenance_sha256": file_sha256(source / "provenance.json"),
        "source": parent_provenance["source"],
        "source_version": parent_provenance["source_version"],
        "source_doi": parent_provenance["source_doi"],
        "license": parent_provenance["license"],
        "source_archive_sha256": parent_provenance["source_archive_sha256"],
        "augmentation": {
            "scope": "train_only",
            "method": "one deterministic context crop per fracture-positive training image",
            "context_scale": args.context_scale,
            "minimum_crop_fraction": 0.30,
            "maximum_crop_fraction": 0.75,
            **dict(augmentation_counts),
        },
        "counts": {
            split: {
                "images": len(list((target / "images" / split).glob("*"))),
                "labels": len(list((target / "labels" / split).glob("*.txt"))),
            }
            for split in SPLITS
        },
        "validation_and_test_policy": {
            "frozen_from_parent": True,
            "byte_identical_verified": True,
            "test_not_used_for_tuning": True,
        },
        "hard_limitations": parent_provenance["hard_limitations"],
        "claim_status": "engineering_candidate_only",
    }
    (target / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(provenance, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
