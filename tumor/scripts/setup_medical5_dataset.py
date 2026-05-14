"""Prepare the Medical 5 YOLO dataset inside Desktop\\MEDAI\\datasets.

This script:
- extracts the provided zip
- fixes data.yaml paths for local training
- keeps the original archive untouched
"""

from __future__ import annotations

import argparse
import shutil
import zipfile
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
TUMOR_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = TUMOR_ROOT.parent


def prepare_dataset(zip_path: Path, target_root: Path) -> Path:
    if target_root.exists():
        shutil.rmtree(target_root)
    target_root.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as archive:
        archive.extractall(target_root)

    yaml_path = target_root / "data.yaml"
    if not yaml_path.exists():
        raise FileNotFoundError(f"Expected data.yaml inside {target_root}")

    yaml_text = yaml_path.read_text(encoding="utf-8")
    yaml_text = yaml_text.replace("../train/images", "train/images")
    yaml_text = yaml_text.replace("../valid/images", "valid/images")
    yaml_text = yaml_text.replace("../test/images", "test/images")
    yaml_path.write_text(yaml_text, encoding="utf-8")
    return yaml_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract and prepare the Medical 5 YOLO dataset.")
    parser.add_argument(
        "--zip",
        default=str(Path.home() / "Downloads/medical 5.v1i.yolov11.zip"),
        help="Path to the Medical 5 zip file.",
    )
    parser.add_argument(
        "--target",
        default=str(MEDAI_ROOT / "datasets/medical5_dataset"),
        help="Extraction target folder.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    yaml_path = prepare_dataset(Path(args.zip), Path(args.target))
    print(f"Medical 5 dataset prepared at: {yaml_path.parent}")
    print(f"Training YAML: {yaml_path}")


if __name__ == "__main__":
    main()

