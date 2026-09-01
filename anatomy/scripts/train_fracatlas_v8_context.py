"""Train a train-only context-crop FracAtlas engineering candidate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.training_run_layout import (  # noqa: E402
    begin_run_manifest,
    finish_run_manifest,
    prepare_run_directory,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--device", default="0")
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--name", default="fracatlas_v8_context_pilot")
    args = parser.parse_args()
    if args.epochs < 1:
        raise ValueError("epochs must be positive")

    from ultralytics import YOLO

    data = ROOT / "datasets/fracatlas_v8_context_yolo/data.yaml"
    if not data.is_file():
        raise FileNotFoundError(f"build the context dataset first: {data}")
    parameters = {
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "device": args.device,
        "workers": 2,
        "seed": 14394,
        "deterministic": True,
    }
    run_dir = prepare_run_directory(
        ROOT / "shared/runs",
        module="anatomy",
        task="fracture-detection",
        dataset="fracatlas-v8-context",
        run_name=args.name,
    )
    (run_dir / "config" / "requested_parameters.json").write_text(
        json.dumps(parameters, indent=2) + "\n", encoding="utf-8"
    )
    manifest = begin_run_manifest(
        run_dir,
        module="anatomy",
        task="fracture-detection",
        dataset="fracatlas-v8-context",
        model="yolo11s",
        parameters=parameters,
        references=[
            "https://doi.org/10.1038/s41597-023-02432-4",
            "https://doi.org/10.6084/m9.figshare.22363012",
        ],
    )
    model = YOLO(str(ROOT / "shared/yolo11s.pt"))
    try:
        model.train(
            data=str(data),
            epochs=args.epochs,
            imgsz=args.imgsz,
            batch=args.batch,
            device=args.device,
            workers=2,
            patience=max(10, min(25, args.epochs)),
            project=str(run_dir),
            name="trainer",
            exist_ok=True,
            pretrained=True,
            seed=14394,
            deterministic=True,
            close_mosaic=min(10, max(1, args.epochs // 4)),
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
    except Exception as exc:
        finish_run_manifest(run_dir, manifest, status="failed", error=repr(exc))
        raise
    finish_run_manifest(run_dir, manifest, status="completed", organize=True)
    print(f"Governed training run: {run_dir}")


if __name__ == "__main__":
    main()
