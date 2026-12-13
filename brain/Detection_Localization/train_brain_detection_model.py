"""Train a brain lesion detector first, before adding classification layers on top."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
DEFAULT_DATASET = MEDAI_ROOT / "datasets/brain_detection_yolov11/data.yaml"
DEFAULT_MODEL = SHARED_ROOT / "yolo11n.pt"
DEFAULT_PROJECT = SHARED_ROOT / "runs/detect"
DEFAULT_RUN_NAME = "brain_yolo11n_localization"
USE_CUDA_DEPS = os.environ.get("MEDAI_USE_CUDA_DEPS", "0") == "1"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))

PYDEPS = SHARED_ROOT / "pydeps"
PYDEPS_CUDA = SHARED_ROOT / "pydeps_cuda"


def add_dependency_paths_for_training(use_cuda: bool) -> None:
    """Set dependency search order for training without overcomplicating runtime behavior."""
    ordered_paths: list[Path] = []
    if use_cuda and PYDEPS_CUDA.exists():
        ordered_paths.append(PYDEPS_CUDA)
    if PYDEPS.exists():
        ordered_paths.append(PYDEPS)

    insert_index = 1 if str(SHARED_ROOT) in sys.path else 0
    for dep_path in reversed(ordered_paths):
        dep_str = str(dep_path)
        if dep_str in sys.path:
            sys.path.remove(dep_str)
        sys.path.insert(insert_index, dep_str)


add_dependency_paths_for_training(USE_CUDA_DEPS)
from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the brain localization detector.")
    parser.add_argument("--data", default=str(DEFAULT_DATASET))
    parser.add_argument("--model", default=str(DEFAULT_MODEL))
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--device", default="0")
    parser.add_argument("--name", default=DEFAULT_RUN_NAME)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--project", default=str(DEFAULT_PROJECT))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print("=== BRAIN DETECTOR TRAINING ===")
    print(f"Data: {args.data}")
    print(f"Model: {args.model}")
    print(f"Epochs: {args.epochs} | Image size: {args.imgsz} | Batch: {args.batch}")
    print(f"Device: {args.device} | Run name: {args.name}")
    print(f"CUDA dependency mode: {USE_CUDA_DEPS}")

    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=args.device,
        project=args.project,
        name=args.name,
        exist_ok=True,
        patience=args.patience,
        erasing=0.0,
        cos_lr=True,
        close_mosaic=15,
        plots=True,
    )


if __name__ == "__main__":
    main()
