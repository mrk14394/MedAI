"""
eval_v3_vs_v4.py
Evaluate wrist_merged_v3 vs wrist_merged_v4 on the shared test set.
If v4 wins on mAP50, update MODEL_REGISTRY.json automatically.

Usage:
    venv\\Scripts\\python.exe wrist/scripts/eval_v3_vs_v4.py
"""

import sys, json, datetime
from pathlib import Path
from multiprocessing import freeze_support

ROOT       = Path(r"D:\MedAI_Workspace\MedAI")
V3_WEIGHTS = ROOT / "shared/runs/detect/wrist_merged_v3/weights/best.pt"
V4_WEIGHTS = ROOT / "shared/runs/detect/wrist_merged_v4/weights/best.pt"
DATA_YAML  = ROOT / "datasets/wrist_merged_v4/data.yaml"
REGISTRY   = ROOT / "shared/MODEL_REGISTRY.json"

CONF  = 0.01
IOU   = 0.70
IMGSZ = 640


def run_eval(name, weights, data_yaml):
    from ultralytics import YOLO
    import torch
    device = "0" if torch.cuda.is_available() else "cpu"
    print(f"\n{'='*60}\nEvaluating: {name}  [device={device}]\n{'='*60}")
    model = YOLO(str(weights))
    results = model.val(
        data=str(data_yaml),
        split="test",
        conf=CONF,
        iou=IOU,
        imgsz=IMGSZ,
        device=device,
        workers=0,
        verbose=True,
        plots=False,
    )
    metrics = {
        "mAP50":     float(results.box.map50),
        "mAP50_95":  float(results.box.map),
        "precision": float(results.box.mp),
        "recall":    float(results.box.mr),
    }
    print(f"\n[{name}] Results: " + "  ".join(f"{k}={v:.4f}" for k, v in metrics.items()))
    return metrics


def update_registry(v3_metrics, v4_metrics):
    with open(REGISTRY) as f:
        registry = json.load(f)

    backup = str(REGISTRY).replace(
        ".json", f"_backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    import shutil; shutil.copy2(REGISTRY, backup)
    print(f"Registry backup: {backup}")

    registry["wrist_detection_primary"] = {
        "name": "wrist_merged_v4",
        "weights": str(V4_WEIGHTS).replace("\\", "/"),
        "model_type": "YOLO11s",
        "classes": ["fracture"],
        "nc": 1,
        "imgsz": IMGSZ,
        "test_metrics": {
            **v4_metrics,
            "conf":      CONF,
            "iou":       IOU,
            "split":     "test",
            "dataset":   "wrist_merged_v4",
            "evaluated": datetime.datetime.now().strftime("%Y-%m-%d"),
        },
        "notes": (
            f"Replaced wrist_merged_v3 (mAP50={v3_metrics['mAP50']:.4f}) "
            f"after test-set eval on wrist_merged_v4 dataset. "
            f"v4 mAP50={v4_metrics['mAP50']:.4f}."
        ),
    }

    with open(REGISTRY, "w") as f:
        json.dump(registry, f, indent=2)
    print("MODEL_REGISTRY updated: wrist_detection_primary -> wrist_merged_v4")


def main():
    v3 = run_eval("wrist_merged_v3", V3_WEIGHTS, DATA_YAML)
    v4 = run_eval("wrist_merged_v4", V4_WEIGHTS, DATA_YAML)

    print(f"\n{'='*60}")
    print("COMPARISON — Test Set (conf={CONF}, iou={IOU})")
    print(f"{'='*60}")
    print(f"{'Metric':14s}  {'v3':>10}  {'v4':>10}  {'Delta':>10}  Winner")
    for metric in ["mAP50", "mAP50_95", "precision", "recall"]:
        v3v, v4v = v3[metric], v4[metric]
        w = "v4" if v4v >= v3v else "v3"
        print(f"{metric:14s}  {v3v:>10.4f}  {v4v:>10.4f}  {v4v-v3v:>+10.4f}  {w}")

    winner = "v4" if v4["mAP50"] >= v3["mAP50"] else "v3"
    print(f"\nOverall winner (mAP50): {winner.upper()}")

    if winner == "v4":
        print("\nUpdating MODEL_REGISTRY...")
        update_registry(v3, v4)
    else:
        print(f"\nv3 remains primary — registry unchanged.")

    print("\nDone.")


if __name__ == "__main__":
    freeze_support()
    main()
