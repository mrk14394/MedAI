"""
Wrist fracture detection — fine-tune v4
Base model : wrist_merged_v3 best.pt
Dataset    : wrist_merged_v4  (wrist_merged_v2 + 500 background/normal images)
Key fixes  : background images added to fix precision/recall imbalance
             workers=0 to prevent shared-memory bloat (error 1455 / C: full)
Run with   : D:\MedAI_Workspace\MedAI\venv\Scripts\python.exe train_wrist_v4.py
"""

from pathlib import Path
from multiprocessing import freeze_support

# ── paths ──────────────────────────────────────────────────────────────────
BASE        = Path(r"D:\MedAI_Workspace\MedAI")
WEIGHTS     = BASE / "shared/runs/detect/wrist_merged_v3/weights/best.pt"
DATA_YAML   = BASE / "datasets/wrist_merged_v4/data.yaml"
PROJECT_DIR = BASE / "shared/runs/detect"
RUN_NAME    = "wrist_merged_v4"

def main():
    # Sanity checks
    assert WEIGHTS.exists(),   f"base weights not found: {WEIGHTS}"
    assert DATA_YAML.exists(), f"data.yaml not found: {DATA_YAML}"

    from ultralytics import YOLO

    # ── load & train ───────────────────────────────────────────────────────
    # Resume from last checkpoint if it exists (epoch 52 was reached before crash)
    LAST_PT = PROJECT_DIR / RUN_NAME / "weights/last.pt"
    resume  = LAST_PT.exists()

    if resume:
        print(f"  ↻ Resuming from {LAST_PT}")
        model = YOLO(str(LAST_PT))
    else:
        model = YOLO(str(WEIGHTS))

    results = model.train(
        data        = str(DATA_YAML),
        epochs      = 100,
        patience    = 30,       # early-stop: same as v3
        imgsz       = 640,
        batch       = 8,
        optimizer   = "auto",
        lr0         = 0.001,    # conservative fine-tune from strong base
        lrf         = 0.01,
        cos_lr      = True,
        close_mosaic= 20,
        box         = 9.0,      # heavier box loss
        cls         = 0.3,      # lighter cls loss
        device      = "0",      # RTX 4050
        workers     = 0,        # 0 = no forked processes → no shared-mem mapping on C:
        amp         = True,
        project     = str(PROJECT_DIR),
        name        = RUN_NAME,
        exist_ok    = True,
        resume      = resume,   # continue from last epoch
        save_period = 10,
        plots       = True,
        seed        = 42,
    )

    print("\n✓ Training complete")
    print(f"  Best model : {PROJECT_DIR / RUN_NAME / 'weights/best.pt'}")
    print(f"  mAP50      : {results.results_dict.get('metrics/mAP50(B)', 'N/A'):.4f}")

if __name__ == "__main__":
    freeze_support()
    main()
