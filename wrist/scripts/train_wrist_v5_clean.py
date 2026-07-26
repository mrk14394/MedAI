"""Train Wrist v5 from generic YOLO11s weights on the leakage-clean dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from multiprocessing import freeze_support
from pathlib import Path


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=root / "datasets/wrist_merged_v5_clean/data.yaml")
    parser.add_argument("--base-weights", type=Path, default=root / "shared/yolo11s.pt")
    parser.add_argument("--project", type=Path, default=root / "shared/runs/detect")
    parser.add_argument("--name", default="wrist_v5_clean_yolo11s")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="0")
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_dataset(data_yaml: Path) -> dict[str, object]:
    dataset_root = data_yaml.parent
    if dataset_root.name == "wrist_merged_v5_clean":
        raise RuntimeError(
            "wrist_merged_v5_clean is exact-hash clean but still has cross-split source/patient identities. "
            "Use train_wrist_v6_group_clean.py instead."
        )
    audit_path = dataset_root / "audit_summary.json"
    if not audit_path.is_file():
        raise FileNotFoundError(f"Missing dataset audit: {audit_path}")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if int(audit.get("cross_split_duplicate_groups", -1)) != 205:
        raise ValueError("Unexpected source audit; inspect dataset lineage before training")
    expected = {"train": 20359, "valid": 3904, "test": 4251}
    for split, count in expected.items():
        actual = len(list((dataset_root / split / "images").iterdir()))
        if actual != count:
            raise ValueError(f"{split} image count changed: expected {count}, found {actual}")
    return audit


def main() -> None:
    args = parse_args()
    data_yaml = args.data.resolve()
    base_weights = args.base_weights.resolve()
    project = args.project.resolve()
    run_dir = project / args.name
    if not data_yaml.is_file():
        raise FileNotFoundError(data_yaml)
    if not base_weights.is_file():
        raise FileNotFoundError(base_weights)
    audit = validate_dataset(data_yaml)

    from ultralytics import YOLO

    last_weights = run_dir / "weights/last.pt"
    if args.resume:
        if not last_weights.is_file():
            raise FileNotFoundError(f"Cannot resume; checkpoint missing: {last_weights}")
        model = YOLO(str(last_weights))
        model.train(resume=True)
        return
    if run_dir.exists():
        raise FileExistsError(f"Run already exists; use --resume or a new --name: {run_dir}")

    run_dir.mkdir(parents=True, exist_ok=False)
    lineage = {
        "schema_version": 1,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "base_weights": str(base_weights),
        "base_weights_sha256": file_sha256(base_weights),
        "dataset": str(data_yaml),
        "dataset_audit": {
            "unique_content_groups": audit["unique_content_groups"],
            "duplicate_files_removed": audit["duplicate_files_removed"],
            "cross_split_duplicate_groups_removed": audit["cross_split_duplicate_groups"],
        },
        "note": "Fresh transfer learning from generic weights; no Wrist v4/v3 checkpoint used.",
    }
    (run_dir / "training_lineage.json").write_text(json.dumps(lineage, indent=2), encoding="utf-8")

    model = YOLO(str(base_weights))
    model.train(
        data=str(data_yaml),
        epochs=args.epochs,
        patience=25,
        imgsz=args.imgsz,
        batch=args.batch,
        optimizer="AdamW",
        lr0=0.001,
        lrf=0.01,
        weight_decay=0.0005,
        cos_lr=True,
        warmup_epochs=3.0,
        box=9.0,
        cls=0.3,
        dfl=1.5,
        hsv_h=0.0,
        hsv_s=0.0,
        hsv_v=0.15,
        degrees=7.0,
        translate=0.08,
        scale=0.25,
        shear=0.0,
        perspective=0.0,
        fliplr=0.5,
        flipud=0.0,
        mosaic=0.5,
        mixup=0.0,
        close_mosaic=10,
        device=args.device,
        workers=0,
        amp=True,
        project=str(project),
        name=args.name,
        exist_ok=True,
        save_period=10,
        plots=True,
        seed=42,
        deterministic=True,
        val=True,
        verbose=True,
    )


if __name__ == "__main__":
    freeze_support()
    main()
