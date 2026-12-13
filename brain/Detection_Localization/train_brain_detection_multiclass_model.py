"""Train a lightweight multi-class brain finding detector on Medical 5."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
TUMOR_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = TUMOR_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12) or not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()

for deps in ("pydeps", "pydeps_cuda"):
    deps_path = SHARED_ROOT / deps
    if deps_path.exists():
        sys.path.insert(0, str(deps_path))

from ultralytics import YOLO


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train Medical 5 multi-class detection.")
    parser.add_argument("--data", default=str(MEDAI_ROOT / "datasets/medical5_dataset/data.yaml"))
    parser.add_argument("--model", default=str(SHARED_ROOT / "yolo11n.pt"))
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--device", default="0")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--name", default="medical5_yolo11n_clinical")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model = YOLO(args.model)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=args.device,
        project=str(SHARED_ROOT / "runs/detect"),
        name=args.name,
        exist_ok=True,
        patience=20,
        cache=False,
        close_mosaic=15,
        cos_lr=True,
        plots=True,
    )


if __name__ == "__main__":
    main()
