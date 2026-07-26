"""Train wrist fracture detector on merged dataset v2 (includes GRAZPEDWRI-DX).

Dataset: datasets/wrist_merged_v2  (~27k+ train images, GRAZPEDWRI-DX + prior sources)
Model:   YOLO11s  ->  wrist_merged_v3

Run from:  D:/MedAI_Workspace/MedAI/shared/
  python ../wrist/scripts/train_wrist_merged_v3.py

Or via PS1 runner:
  cd D:/MedAI_Workspace/MedAI/wrist
  ./run_train_wrist_merged_v3.ps1
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
WRIST_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = WRIST_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"

# pydeps_cuda MUST sit at index 0 so CUDA torch wins over the CPU build in pydeps.
# Insert pydeps first (goes to 0), then pydeps_cuda (pushes pydeps to 1, sits at 0).
for dep in [SHARED_ROOT / "pydeps", SHARED_ROOT / "pydeps_cuda"]:
    if dep.exists() and str(dep) not in sys.path:
        sys.path.insert(0, str(dep))

from ultralytics import YOLO  # noqa: E402

DATA_YAML  = str(MEDAI_ROOT / "datasets" / "wrist_merged_v2" / "data.yaml")
PRETRAIN   = str(SHARED_ROOT / "yolo11s.pt")
OUTPUT_DIR = str(SHARED_ROOT / "runs" / "detect")
RUN_NAME   = "wrist_merged_v3"


def main() -> None:
    model = YOLO(PRETRAIN)
    model.train(
        data=DATA_YAML,
        epochs=120,
        imgsz=640,
        batch=8,
        workers=1,
        device=0,              # RTX 4050 -- pydeps_cuda loaded first so CUDA torch wins
        project=OUTPUT_DIR,
        name=RUN_NAME,
        exist_ok=True,

        # Recall-focused settings
        conf=0.001,            # very low threshold during training eval
        iou=0.6,
        patience=30,

        # LR + schedule
        cos_lr=True,
        lr0=0.01,
        lrf=0.01,
        warmup_epochs=3,

        # Augmentation -- conservative for medical X-ray
        hsv_h=0.005,           # almost no hue shift (X-rays are grayscale)
        hsv_s=0.2,
        hsv_v=0.3,
        degrees=10.0,          # slight rotation (fracture detection needs rotation robustness)
        translate=0.1,
        scale=0.3,
        shear=2.0,
        flipud=0.0,            # don't flip upside-down (anatomical orientation matters)
        fliplr=0.5,            # left-right flip OK (both wrists represented)
        mosaic=1.0,
        close_mosaic=20,       # disable mosaic last 20 epochs for clean convergence
        erasing=0.0,           # no random erasing (could erase fracture line)
        copy_paste=0.0,

        # Loss weights -- boost recall (obj) relative to cls
        cls=0.5,
        box=7.5,

        cache=False,
        plots=True,
        save=True,
        save_period=10,        # checkpoint every 10 epochs
        verbose=True,
    )

    print(f"\nTraining complete. Weights at:")
    print(f"  {OUTPUT_DIR}/{RUN_NAME}/weights/best.pt")
    print(f"\nNext: update MODEL_REGISTRY.json -> wrist_detection_primary -> wrist_merged_v3")


if __name__ == "__main__":
    main()
