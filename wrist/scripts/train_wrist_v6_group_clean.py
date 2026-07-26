"""Train Wrist v6 from generic YOLO11s weights on group-isolated splits."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from multiprocessing import freeze_support
from pathlib import Path

from train_wrist_v5_clean import file_sha256


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=root / "datasets/wrist_merged_v6_group_clean/data.yaml")
    parser.add_argument("--base-weights", type=Path, default=root / "shared/yolo11s.pt")
    parser.add_argument("--project", type=Path, default=root / "shared/runs/detect")
    parser.add_argument("--name", default="wrist_v6_group_clean_yolo11s")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=12)
    parser.add_argument("--device", default="0")
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def validate_dataset(data_yaml: Path) -> dict[str, object]:
    root = data_yaml.parent
    audit_path = root / "audit_summary.json"
    if not audit_path.is_file():
        raise FileNotFoundError(audit_path)
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if int(audit.get("cross_split_identity_groups_after", -1)) != 0:
        raise ValueError("Dataset fails group-isolation gate")
    for split in ("train", "valid", "test"):
        expected = int(audit["target"][split]["images"])
        images = len(list((root / split / "images").iterdir()))
        labels = len(list((root / split / "labels").glob("*.txt")))
        if images != expected or labels != expected:
            raise ValueError(f"{split}: expected {expected} image/label pairs, found {images}/{labels}")
    return audit


def main() -> None:
    args = parse_args()
    data = args.data.resolve()
    base_weights = args.base_weights.resolve()
    project = args.project.resolve()
    run_dir = project / args.name
    if not data.is_file() or not base_weights.is_file():
        raise FileNotFoundError(f"Missing data or base weights: {data}, {base_weights}")
    audit = validate_dataset(data)

    from ultralytics import YOLO

    last = run_dir / "weights/last.pt"
    if args.resume:
        if not last.is_file():
            raise FileNotFoundError(last)
        YOLO(str(last)).train(resume=True)
        return
    if run_dir.exists():
        raise FileExistsError(f"Run exists; use --resume or a different --name: {run_dir}")

    run_dir.mkdir(parents=True, exist_ok=False)
    lineage = {
        "schema_version": 1,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "base_weights": str(base_weights),
        "base_weights_sha256": file_sha256(base_weights),
        "dataset": str(data),
        "dataset_audit": {
            "identity_groups": audit["identity_groups"],
            "cross_split_identity_groups_after": audit["cross_split_identity_groups_after"],
            "target": audit["target"],
            "limitations": audit["limitations"],
        },
        "note": "Fresh transfer learning from generic weights; no Wrist detector checkpoint used.",
    }
    (run_dir / "training_lineage.json").write_text(json.dumps(lineage, indent=2), encoding="utf-8")

    YOLO(str(base_weights)).train(
        data=str(data), epochs=args.epochs, patience=25, imgsz=args.imgsz, batch=args.batch,
        optimizer="AdamW", lr0=0.001, lrf=0.01, weight_decay=0.0005, cos_lr=True,
        warmup_epochs=3.0, box=9.0, cls=0.3, dfl=1.5,
        hsv_h=0.0, hsv_s=0.0, hsv_v=0.15, degrees=7.0, translate=0.08,
        scale=0.25, shear=0.0, perspective=0.0, fliplr=0.5, flipud=0.0,
        mosaic=0.5, mixup=0.0, close_mosaic=10,
        device=args.device, workers=0, amp=True, project=str(project), name=args.name,
        exist_ok=True, save_period=10, plots=True, seed=42, deterministic=True,
        val=True, verbose=True,
    )


if __name__ == "__main__":
    freeze_support()
    main()
