"""Build a leakage-controlled Wrist v5 detection dataset.

The source dataset is never modified. Exact image duplicates are grouped by
SHA-256, each group is assigned to exactly one split, and mixed polygon/box
labels are normalized to YOLO bounding boxes. A provenance manifest and an
audit summary are emitted beside the new dataset.

Split ownership intentionally favours test, then valid, then train. This keeps
existing held-out cases out of the new training set while making the smallest
possible change to the historical split design.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
SPLITS = ("train", "valid", "test")
SPLIT_PRIORITY = {"train": 0, "valid": 1, "test": 2}


@dataclass(frozen=True)
class Record:
    split: str
    image: Path
    label: Path
    digest: str
    size: int
    boxes: tuple[tuple[float, float, float, float, float], ...]
    polygon_count: int


def parse_args() -> argparse.Namespace:
    medai_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=medai_root / "datasets" / "wrist_merged_v4",
        help="Existing dataset to audit (read-only).",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=medai_root / "datasets" / "wrist_merged_v5_clean",
        help="New dataset path. It must not already exist.",
    )
    parser.add_argument(
        "--cache",
        type=Path,
        default=medai_root / "wrist" / "audits" / "wrist_v4_sha256_cache.json",
        help="Resumable content-hash cache.",
    )
    parser.add_argument("--audit-only", action="store_true", help="Audit without materializing v5.")
    return parser.parse_args()


def atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def load_cache(path: Path) -> dict[str, dict[str, object]]:
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_files(source: Path) -> list[tuple[str, Path]]:
    found: list[tuple[str, Path]] = []
    for split in SPLITS:
        folder = source / split / "images"
        if not folder.is_dir():
            raise FileNotFoundError(f"Missing image directory: {folder}")
        found.extend(
            (split, path)
            for path in sorted(folder.iterdir(), key=lambda item: item.name.lower())
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        )
    return found


def normalized_box(values: Iterable[float]) -> tuple[float, float, float, float, float]:
    numbers = tuple(values)
    if len(numbers) != 5:
        raise ValueError("A YOLO box must contain class, x, y, width, height")
    class_id, x, y, width, height = numbers
    if int(class_id) != 0:
        raise ValueError(f"Unexpected class id: {class_id}")
    if not all(0.0 <= value <= 1.0 for value in (x, y, width, height)):
        raise ValueError(f"Out-of-range box: {numbers}")
    if width <= 0.0 or height <= 0.0:
        raise ValueError(f"Non-positive box: {numbers}")
    return (0.0, x, y, width, height)


def polygon_to_box(numbers: list[float]) -> tuple[float, float, float, float, float]:
    if len(numbers) < 7 or len(numbers) % 2 != 1:
        raise ValueError(f"Malformed polygon with {len(numbers)} values")
    class_id = numbers[0]
    if int(class_id) != 0:
        raise ValueError(f"Unexpected class id: {class_id}")
    xs = numbers[1::2]
    ys = numbers[2::2]
    if not all(0.0 <= value <= 1.0 for value in (*xs, *ys)):
        raise ValueError("Out-of-range polygon coordinate")
    left, right = min(xs), max(xs)
    top, bottom = min(ys), max(ys)
    return normalized_box((0.0, (left + right) / 2.0, (top + bottom) / 2.0, right - left, bottom - top))


def parse_label(path: Path) -> tuple[tuple[tuple[float, float, float, float, float], ...], int]:
    if not path.exists():
        raise FileNotFoundError(f"Missing label file: {path}")
    boxes: list[tuple[float, float, float, float, float]] = []
    polygon_count = 0
    for line_number, line in enumerate(path.read_text(encoding="utf-8", errors="strict").splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            values = [float(token) for token in stripped.split()]
            if len(values) == 5:
                box = normalized_box(values)
            else:
                box = polygon_to_box(values)
                polygon_count += 1
        except ValueError as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
        boxes.append(box)
    # Stable de-duplication of exactly repeated annotations.
    unique = sorted(set(tuple(round(value, 10) for value in box) for box in boxes))
    return tuple(unique), polygon_count


def collect_records(source: Path, cache_path: Path) -> list[Record]:
    cache = load_cache(cache_path)
    files = image_files(source)
    records: list[Record] = []
    changed = 0
    for index, (split, image) in enumerate(files, 1):
        stat = image.stat()
        key = image.relative_to(source).as_posix()
        cached = cache.get(key, {})
        if cached.get("size") == stat.st_size and cached.get("mtime_ns") == stat.st_mtime_ns:
            digest = str(cached["sha256"])
        else:
            digest = sha256(image)
            cache[key] = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns, "sha256": digest}
            changed += 1
        label = source / split / "labels" / f"{image.stem}.txt"
        boxes, polygon_count = parse_label(label)
        records.append(Record(split, image, label, digest, stat.st_size, boxes, polygon_count))
        if changed and (index % 250 == 0):
            atomic_json(cache_path, cache)
        if index % 1000 == 0 or index == len(files):
            print(f"Audited {index}/{len(files)} images", flush=True)
    atomic_json(cache_path, cache)
    return records


def label_signature(record: Record) -> tuple[tuple[float, float, float, float, float], ...]:
    return record.boxes


def choose_annotation(records: list[Record]) -> Record:
    positives = [record for record in records if record.boxes]
    candidates = positives or records
    # Prefer the most complete annotation; ties prefer the assigned held-out source.
    return max(
        candidates,
        key=lambda record: (len(record.boxes), SPLIT_PRIORITY[record.split], -record.polygon_count, record.image.name),
    )


def audit(records: list[Record]) -> tuple[dict[str, object], list[dict[str, object]], dict[str, list[Record]]]:
    groups: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        groups[record.digest].append(record)

    source_counts = Counter(record.split for record in records)
    source_positive = Counter(record.split for record in records if record.boxes)
    source_polygons = Counter(record.split for record in records for _ in range(record.polygon_count))
    cross_split_groups = 0
    conflict_counts: Counter[str] = Counter()
    target_counts: Counter[str] = Counter()
    target_positive: Counter[str] = Counter()
    manifest: list[dict[str, object]] = []

    for digest, members in sorted(groups.items()):
        member_splits = {member.split for member in members}
        assigned_split = max(member_splits, key=lambda split: SPLIT_PRIORITY[split])
        chosen = choose_annotation(members)
        signatures = {label_signature(member) for member in members}
        positive_states = {bool(member.boxes) for member in members}
        if len(positive_states) > 1:
            conflict = "positive_vs_empty"
        elif len(signatures) > 1:
            conflict = "geometry_conflict"
        else:
            conflict = "same_label"
        if len(member_splits) > 1:
            cross_split_groups += 1
            conflict_counts[conflict] += 1
        target_counts[assigned_split] += 1
        target_positive[assigned_split] += int(bool(chosen.boxes))
        manifest.append(
            {
                "sha256": digest,
                "assigned_split": assigned_split,
                "chosen_image": str(chosen.image),
                "chosen_label": str(chosen.label),
                "chosen_box_count": len(chosen.boxes),
                "chosen_polygon_count": chosen.polygon_count,
                "conflict": conflict,
                "sources": [
                    {
                        "split": member.split,
                        "image": str(member.image),
                        "label": str(member.label),
                        "box_count": len(member.boxes),
                        "polygon_count": member.polygon_count,
                    }
                    for member in members
                ],
            }
        )

    summary: dict[str, object] = {
        "policy": {
            "deduplication": "exact SHA-256 image content",
            "split_precedence": ["test", "valid", "train"],
            "annotation_choice": "positive over empty; then greatest box count; then split precedence",
            "polygon_conversion": "axis-aligned bounding box enclosing normalized polygon",
        },
        "source": {
            split: {
                "images": source_counts[split],
                "positive_images": source_positive[split],
                "negative_images": source_counts[split] - source_positive[split],
                "polygon_instances_converted": source_polygons[split],
            }
            for split in SPLITS
        },
        "unique_content_groups": len(groups),
        "duplicate_files_removed": len(records) - len(groups),
        "cross_split_duplicate_groups": cross_split_groups,
        "cross_split_label_conflicts": dict(conflict_counts),
        "target": {
            split: {
                "images": target_counts[split],
                "positive_images": target_positive[split],
                "negative_images": target_counts[split] - target_positive[split],
            }
            for split in SPLITS
        },
    }
    return summary, manifest, groups


def materialize(target: Path, summary: dict[str, object], manifest: list[dict[str, object]], groups: dict[str, list[Record]]) -> None:
    if target.exists():
        raise FileExistsError(f"Target already exists; refusing to overwrite: {target}")
    staging = target.with_name(target.name + ".building")
    if staging.exists():
        raise FileExistsError(f"Staging path already exists; inspect it before retrying: {staging}")
    for split in SPLITS:
        (staging / split / "images").mkdir(parents=True, exist_ok=False)
        (staging / split / "labels").mkdir(parents=True, exist_ok=False)

    manifest_by_hash = {str(row["sha256"]): row for row in manifest}
    hardlinks = 0
    copies = 0
    for index, (digest, members) in enumerate(sorted(groups.items()), 1):
        row = manifest_by_hash[digest]
        assigned_split = str(row["assigned_split"])
        chosen = choose_annotation(members)
        extension = chosen.image.suffix.lower()
        stem = f"wrist_{digest[:16]}"
        destination_image = staging / assigned_split / "images" / f"{stem}{extension}"
        destination_label = staging / assigned_split / "labels" / f"{stem}.txt"
        try:
            os.link(chosen.image, destination_image)
            hardlinks += 1
        except OSError:
            shutil.copy2(chosen.image, destination_image)
            copies += 1
        destination_label.write_text(
            "".join(" ".join(f"{value:.10f}" for value in box) + "\n" for box in chosen.boxes),
            encoding="utf-8",
        )
        row["output_image"] = str(destination_image.relative_to(staging))
        row["output_label"] = str(destination_label.relative_to(staging))
        if index % 1000 == 0 or index == len(groups):
            print(f"Materialized {index}/{len(groups)} unique images", flush=True)

    summary["materialization"] = {"hardlinks": hardlinks, "copies": copies}
    (staging / "data.yaml").write_text(
        "path: " + staging.as_posix() + "\n"
        "train: train/images\n"
        "val: valid/images\n"
        "test: test/images\n\n"
        "names:\n  0: fracture\n",
        encoding="utf-8",
    )
    atomic_json(staging / "audit_summary.json", summary)
    atomic_json(staging / "provenance_manifest.json", manifest)
    with (staging / "provenance_manifest.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("sha256", "assigned_split", "conflict", "chosen_box_count", "chosen_polygon_count", "chosen_image", "chosen_label", "output_image", "output_label"),
        )
        writer.writeheader()
        for row in manifest:
            writer.writerow({key: row.get(key, "") for key in writer.fieldnames})

    # Update the path only after the atomic directory move.
    os.replace(staging, target)
    yaml_path = target / "data.yaml"
    yaml_path.write_text(yaml_path.read_text(encoding="utf-8").replace(staging.as_posix(), target.as_posix()), encoding="utf-8")


def main() -> None:
    args = parse_args()
    source = args.source.resolve()
    target = args.target.resolve()
    records = collect_records(source, args.cache.resolve())
    summary, manifest, groups = audit(records)
    audit_dir = Path(__file__).resolve().parents[1] / "audits"
    atomic_json(audit_dir / "wrist_v4_to_v5_audit_summary.json", summary)
    atomic_json(audit_dir / "wrist_v4_to_v5_provenance_manifest.json", manifest)
    print(json.dumps(summary, indent=2), flush=True)
    if not args.audit_only:
        materialize(target, summary, manifest, groups)
        print(f"Created leakage-controlled dataset: {target}", flush=True)


if __name__ == "__main__":
    main()
