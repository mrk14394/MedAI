"""Held-out engineering evaluation for a versioned FracAtlas candidate."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
THRESHOLDS = (0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def image_operating_points(
    model,
    image_dir: Path,
    label_dir: Path,
    device: str,
    image_size: int,
) -> list[dict]:
    cases: list[tuple[bool, list[float]]] = []
    predictions = model.predict(
        source=str(image_dir),
        conf=min(THRESHOLDS),
        iou=0.70,
        imgsz=image_size,
        batch=8,
        device=device,
        stream=True,
        verbose=False,
    )
    for result in predictions:
        image_path = Path(result.path)
        label_path = label_dir / f"{image_path.stem}.txt"
        has_fracture = bool(label_path.read_text(encoding="utf-8").strip())
        confidences = (
            result.boxes.conf.detach().cpu().numpy().tolist()
            if result.boxes is not None
            else []
        )
        cases.append((has_fracture, [float(value) for value in confidences]))

    rows: list[dict] = []
    for threshold in THRESHOLDS:
        tp = fp = tn = fn = normal_predictions = 0
        for has_fracture, confidences in cases:
            predicted = any(value >= threshold for value in confidences)
            if has_fracture and predicted:
                tp += 1
            elif has_fracture:
                fn += 1
            elif predicted:
                fp += 1
            else:
                tn += 1
            if not has_fracture:
                normal_predictions += sum(value >= threshold for value in confidences)
        sensitivity = safe_div(tp, tp + fn)
        specificity = safe_div(tn, tn + fp)
        rows.append(
            {
                "threshold": threshold,
                "image_tp": tp,
                "image_fp": fp,
                "image_tn": tn,
                "image_fn": fn,
                "sensitivity": sensitivity,
                "specificity": specificity,
                "precision": safe_div(tp, tp + fp),
                "negative_predictive_value": safe_div(tn, tn + fn),
                "balanced_accuracy": (sensitivity + specificity) / 2.0,
                "normal_fp_per_image": safe_div(normal_predictions, tn + fp),
            }
        )
    return rows


def choose_operating_point(rows: list[dict]) -> tuple[dict, str]:
    bounded = [row for row in rows if row["specificity"] >= 0.90]
    if bounded:
        return max(bounded, key=lambda row: (row["sensitivity"], row["precision"], row["threshold"])), "max sensitivity with specificity >= 0.90"
    return max(rows, key=lambda row: row["balanced_accuracy"]), "max balanced accuracy; specificity >= 0.90 unavailable"


def count_test_cases(image_dir: Path, label_dir: Path) -> dict[str, int]:
    images = sorted(image_dir.glob("*"))
    fracture_images = 0
    fracture_instances = 0
    for image_path in images:
        label_path = label_dir / f"{image_path.stem}.txt"
        if not label_path.is_file():
            raise FileNotFoundError(label_path)
        labels = [line for line in label_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        fracture_images += int(bool(labels))
        fracture_instances += len(labels)
    return {
        "images": len(images),
        "fractured": fracture_images,
        "non_fractured": len(images) - fracture_images,
        "fracture_instances": fracture_instances,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--weights",
        type=Path,
        default=ROOT / "shared/runs/detect/fracatlas_v7_yolo11s/weights/best.pt",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "datasets/fracatlas_v7_yolo",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "anatomy/evaluations/fracatlas_v7_yolo11s_test",
    )
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()

    from ultralytics import YOLO

    weights = args.weights.resolve()
    dataset = args.dataset.resolve()
    data = dataset / "data.yaml"
    provenance_path = dataset / "provenance.json"
    output_dir = args.output_dir.resolve()
    if not weights.is_file():
        raise FileNotFoundError(weights)
    if not data.is_file():
        raise FileNotFoundError(data)
    if not provenance_path.is_file():
        raise FileNotFoundError(provenance_path)
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite held-out evaluation: {output_dir}")
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    model = YOLO(str(weights))
    result = model.val(
        data=str(data),
        split="test",
        conf=0.001,
        iou=0.70,
        imgsz=args.imgsz,
        batch=8,
        device=args.device,
        workers=0,
        plots=True,
        project=str(output_dir),
        name="ultralytics",
        exist_ok=True,
        verbose=True,
    )
    image_dir = dataset / "images/test"
    label_dir = dataset / "labels/test"
    operating_points = image_operating_points(
        model,
        image_dir,
        label_dir,
        args.device,
        args.imgsz,
    )
    selected, rationale = choose_operating_point(operating_points)
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "operating_points.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(operating_points[0]))
        writer.writeheader()
        writer.writerows(operating_points)
    report = {
        "schema_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(weights),
        "weights_sha256": file_sha256(weights),
        "data": str(data),
        "source_doi": provenance["source_doi"],
        "source_archive_sha256": provenance["source_archive_sha256"],
        "split": "test",
        "test_counts": count_test_cases(image_dir, label_dir),
        "metrics": {
            "precision": float(result.box.mp),
            "recall": float(result.box.mr),
            "mAP50": float(result.box.map50),
            "mAP50_95": float(result.box.map),
        },
        "recommended_operating_point": selected,
        "operating_point_rationale": rationale,
        "claim_status": provenance.get("claim_status", "engineering_baseline_only"),
        "hard_limitations": provenance["hard_limitations"],
    }
    output = output_dir / "evaluation_summary.json"
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
