"""Held-out engineering evaluation for the FracAtlas v7 candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--weights",
        type=Path,
        default=ROOT / "shared/runs/detect/fracatlas_v7_yolo11s/weights/best.pt",
    )
    parser.add_argument("--device", default="0")
    args = parser.parse_args()

    from ultralytics import YOLO

    weights = args.weights.resolve()
    data = (ROOT / "datasets/fracatlas_v7_yolo/data.yaml").resolve()
    provenance = json.loads(
        (ROOT / "datasets/fracatlas_v7_yolo/provenance.json").read_text(encoding="utf-8")
    )
    if not weights.is_file():
        raise FileNotFoundError(weights)
    model = YOLO(str(weights))
    result = model.val(
        data=str(data),
        split="test",
        conf=0.001,
        iou=0.70,
        imgsz=768,
        batch=8,
        device=args.device,
        workers=0,
        plots=True,
        project=str(ROOT / "anatomy/evaluations/fracatlas_v7_yolo11s_test"),
        name="ultralytics",
        exist_ok=True,
        verbose=True,
    )
    report = {
        "schema_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(weights),
        "weights_sha256": file_sha256(weights),
        "data": str(data),
        "source_doi": provenance["source_doi"],
        "source_archive_sha256": provenance["source_archive_sha256"],
        "split": "test",
        "test_counts": provenance["counts"]["test"],
        "metrics": {
            "precision": float(result.box.mp),
            "recall": float(result.box.mr),
            "mAP50": float(result.box.map50),
            "mAP50_95": float(result.box.map),
        },
        "claim_status": "engineering_baseline_only",
        "hard_limitations": provenance["hard_limitations"],
    }
    output = ROOT / "anatomy/evaluations/fracatlas_v7_yolo11s_test/evaluation_summary.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
