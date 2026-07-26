"""Train the non-active FracAtlas v7 multi-anatomy engineering baseline."""

from __future__ import annotations

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()

    from ultralytics import YOLO

    run_dir = ROOT / "shared/runs/detect/fracatlas_v7_yolo11s"
    resume_checkpoint = run_dir / "weights/last.pt"
    if args.resume:
        if not resume_checkpoint.is_file():
            raise FileNotFoundError(resume_checkpoint)
        model = YOLO(str(resume_checkpoint))
        model.train(resume=True, device=args.device)
        return

    data = ROOT / "datasets/fracatlas_v7_yolo/data.yaml"
    if not data.is_file():
        raise FileNotFoundError(f"build the dataset first: {data}")
    model = YOLO(str(ROOT / "shared/yolo11s.pt"))
    model.train(
        data=str(data),
        epochs=args.epochs,
        imgsz=768,
        batch=8,
        device=args.device,
        workers=2,
        patience=25,
        project=str(ROOT / "shared/runs/detect"),
        name="fracatlas_v7_yolo11s",
        exist_ok=False,
        pretrained=True,
        seed=14394,
        deterministic=True,
        close_mosaic=10,
        degrees=5.0,
        translate=0.08,
        scale=0.20,
        shear=0.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=0.5,
        mixup=0.0,
        copy_paste=0.0,
        hsv_h=0.01,
        hsv_s=0.15,
        hsv_v=0.12,
        plots=True,
        verbose=True,
    )


if __name__ == "__main__":
    main()
