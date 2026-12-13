"""Normalize mixed brain detection labels into plain YOLO bounding boxes."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


DEFAULT_DATASET_ROOT = Path(r"D:\MedAI_Workspace\MedAI\datasets\brain_detection_yolov11")
LABEL_SPLITS = ("train", "valid", "test")
CACHE_FILES = ("train/labels.cache", "valid/labels.cache", "test/labels.cache")


def polygon_to_bbox(values: list[float]) -> tuple[float, float, float, float]:
    xs = values[0::2]
    ys = values[1::2]
    x_min = max(0.0, min(xs))
    x_max = min(1.0, max(xs))
    y_min = max(0.0, min(ys))
    y_max = min(1.0, max(ys))
    x_center = (x_min + x_max) / 2.0
    y_center = (y_min + y_max) / 2.0
    width = max(0.0, x_max - x_min)
    height = max(0.0, y_max - y_min)
    return x_center, y_center, width, height


def normalize_label_file(path: Path) -> tuple[int, int]:
    original = path.read_text(encoding="utf-8").strip().splitlines()
    converted_lines: list[str] = []
    polygon_count = 0
    box_count = 0

    for raw_line in original:
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split()
        class_id = parts[0]
        coords = [float(v) for v in parts[1:]]

        if len(coords) == 4:
            box_count += 1
            x_center, y_center, width, height = coords
        elif len(coords) >= 6 and len(coords) % 2 == 0:
            polygon_count += 1
            x_center, y_center, width, height = polygon_to_bbox(coords)
        else:
            raise ValueError(f"Unsupported label format in {path}: {line}")

        converted_lines.append(
            f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
        )

    content = "\n".join(converted_lines)
    if content:
        content += "\n"
    path.write_text(content, encoding="utf-8")
    return polygon_count, box_count


def backup_labels(dataset_root: Path) -> Path:
    backup_root = dataset_root.parent / f"{dataset_root.name}_labels_backup"
    if backup_root.exists():
        shutil.rmtree(backup_root)
    backup_root.mkdir(parents=True, exist_ok=True)
    for split in LABEL_SPLITS:
        src = dataset_root / split / "labels"
        dst = backup_root / split / "labels"
        shutil.copytree(src, dst)
    return backup_root


def remove_cache_files(dataset_root: Path) -> list[Path]:
    removed = []
    for rel in CACHE_FILES:
        path = dataset_root / rel
        if path.exists():
            path.unlink()
            removed.append(path)
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize mixed detect/segment labels into plain YOLO boxes.")
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET_ROOT))
    args = parser.parse_args()

    dataset_root = Path(args.dataset)
    if not dataset_root.exists():
        raise FileNotFoundError(f"Dataset root not found: {dataset_root}")

    backup_root = backup_labels(dataset_root)
    print("=== LABEL CLEANUP ===")
    print(f"Dataset: {dataset_root}")
    print(f"Backup: {backup_root}")

    total_polygons = 0
    total_boxes = 0
    file_count = 0
    for split in LABEL_SPLITS:
        label_dir = dataset_root / split / "labels"
        for label_file in sorted(label_dir.glob("*.txt")):
            polygons, boxes = normalize_label_file(label_file)
            total_polygons += polygons
            total_boxes += boxes
            file_count += 1

    removed = remove_cache_files(dataset_root)
    print(f"Files processed: {file_count}")
    print(f"Polygon labels converted: {total_polygons}")
    print(f"Existing box labels kept: {total_boxes}")
    print("Removed caches:")
    for path in removed:
        print(f"- {path}")


if __name__ == "__main__":
    main()
