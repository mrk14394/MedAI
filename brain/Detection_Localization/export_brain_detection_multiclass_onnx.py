"""Export a trained Medical 5 model to ONNX and optionally quantize it."""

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

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))
for deps in ("pydeps", "pydeps_cuda"):
    deps_path = SHARED_ROOT / deps
    if deps_path.exists():
        sys.path.insert(0, str(deps_path))

from ultralytics import YOLO

from medai_extensions.performance_tools import export_yolo_to_onnx


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export Medical 5 model to ONNX.")
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/medical5_yolo11n_clinical/weights/best.pt"))
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--quantize", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    exported = export_yolo_to_onnx(YOLO, args.model, str(Path(args.model).with_suffix(".onnx")), args.imgsz, print, quantize=args.quantize)
    if exported:
        print(f"Export ready: {exported}")


if __name__ == "__main__":
    main()
