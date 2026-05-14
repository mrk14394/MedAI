import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
TUMOR_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = TUMOR_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"

for deps in ("pydeps", "pydeps_cuda"):
    deps_path = SHARED_ROOT / deps
    if deps_path.exists():
        sys.path.insert(0, str(deps_path))

from ultralytics import YOLO


def main() -> None:
    model = YOLO(str(SHARED_ROOT / "yolo11s.pt"))
    model.train(
        data=str(MEDAI_ROOT / "datasets/tumor_dataset/data.yaml"),
        epochs=100,
        imgsz=640,
        batch=8,
        workers=0,
        device=0,
        project=str(SHARED_ROOT / "runs/detect"),
        name="tumor_yolo11s_img640",
        exist_ok=True,
        patience=30,
        erasing=0.0,
        cos_lr=True,
        close_mosaic=20,
        plots=True,
    )


if __name__ == "__main__":
    main()
