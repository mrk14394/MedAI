"""Evaluate a Wrist detector with localization and clinical operating metrics.

This evaluator is read-only with respect to the model registry. It records the
model hash, standard Ultralytics detection metrics, and threshold-dependent
image/localization metrics on one explicitly selected split.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


THRESHOLDS = (0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=root / "datasets/wrist_merged_v6_group_clean/data.yaml")
    parser.add_argument("--split", choices=("train", "val", "test"), default="test")
    parser.add_argument("--name", required=True)
    parser.add_argument("--output-root", type=Path, default=root / "wrist/evaluations")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="0")
    parser.add_argument("--iou", type=float, default=0.70, help="NMS IoU threshold.")
    parser.add_argument("--match-iou", type=float, default=0.50, help="GT matching IoU threshold.")
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_data_yaml(path: Path) -> tuple[Path, dict[str, str]]:
    import yaml

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    base = Path(str(raw.get("path", path.parent)))
    if not base.is_absolute():
        base = (path.parent / base).resolve()
    mapping = {
        "train": str(raw["train"]),
        "val": str(raw["val"]),
        "test": str(raw["test"]),
    }
    return base, mapping


def yolo_boxes(label_path: Path, width: int, height: int) -> list[tuple[float, float, float, float]]:
    boxes: list[tuple[float, float, float, float]] = []
    for line in label_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        class_id, cx, cy, box_width, box_height = (float(token) for token in line.split())
        if int(class_id) != 0:
            continue
        boxes.append(
            (
                (cx - box_width / 2.0) * width,
                (cy - box_height / 2.0) * height,
                (cx + box_width / 2.0) * width,
                (cy + box_height / 2.0) * height,
            )
        )
    return boxes


def intersection_over_union(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0.0, right - left) * max(0.0, bottom - top)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0


def match_boxes(
    ground_truth: list[tuple[float, float, float, float]],
    predictions: list[tuple[float, float, float, float, float]],
    threshold: float,
    match_iou: float,
) -> tuple[int, int, int]:
    candidates = sorted((box for box in predictions if box[4] >= threshold), key=lambda box: box[4], reverse=True)
    used_ground_truth: set[int] = set()
    true_positive = 0
    for prediction in candidates:
        best_index = None
        best_iou = 0.0
        for index, target in enumerate(ground_truth):
            if index in used_ground_truth:
                continue
            score = intersection_over_union(prediction, target)
            if score > best_iou:
                best_iou = score
                best_index = index
        if best_index is not None and best_iou >= match_iou:
            used_ground_truth.add(best_index)
            true_positive += 1
    false_positive = len(candidates) - true_positive
    false_negative = len(ground_truth) - true_positive
    return true_positive, false_positive, false_negative


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def threshold_metrics(cases: list[dict[str, object]], threshold: float, match_iou: float) -> dict[str, float | int]:
    image_tp = image_fp = image_tn = image_fn = 0
    box_tp = box_fp = box_fn = 0
    normal_predictions = 0
    for case in cases:
        ground_truth = case["ground_truth"]
        predictions = case["predictions"]
        has_ground_truth = bool(ground_truth)
        has_prediction = any(box[4] >= threshold for box in predictions)
        if has_ground_truth and has_prediction:
            image_tp += 1
        elif has_ground_truth:
            image_fn += 1
        elif has_prediction:
            image_fp += 1
        else:
            image_tn += 1
        if not has_ground_truth:
            normal_predictions += sum(box[4] >= threshold for box in predictions)
        tp, fp, fn = match_boxes(ground_truth, predictions, threshold, match_iou)
        box_tp += tp
        box_fp += fp
        box_fn += fn

    sensitivity = safe_div(image_tp, image_tp + image_fn)
    specificity = safe_div(image_tn, image_tn + image_fp)
    precision = safe_div(image_tp, image_tp + image_fp)
    box_precision = safe_div(box_tp, box_tp + box_fp)
    box_recall = safe_div(box_tp, box_tp + box_fn)
    return {
        "threshold": threshold,
        "image_tp": image_tp,
        "image_fp": image_fp,
        "image_tn": image_tn,
        "image_fn": image_fn,
        "sensitivity": sensitivity,
        "specificity": specificity,
        "image_precision": precision,
        "negative_predictive_value": safe_div(image_tn, image_tn + image_fn),
        "balanced_accuracy": (sensitivity + specificity) / 2.0,
        "normal_fp_per_image": safe_div(normal_predictions, image_tn + image_fp),
        "box_tp": box_tp,
        "box_fp": box_fp,
        "box_fn": box_fn,
        "box_precision_iou50": box_precision,
        "box_recall_iou50": box_recall,
        "box_f2_iou50": safe_div(5.0 * box_precision * box_recall, 4.0 * box_precision + box_recall),
    }


def choose_operating_point(rows: list[dict[str, float | int]]) -> tuple[dict[str, float | int], str]:
    clinically_bounded = [row for row in rows if row["specificity"] >= 0.90]
    if clinically_bounded:
        return max(clinically_bounded, key=lambda row: (row["sensitivity"], row["box_f2_iou50"], row["threshold"])), "max sensitivity with specificity >= 0.90"
    return max(rows, key=lambda row: (row["balanced_accuracy"], row["box_f2_iou50"])), "max balanced accuracy (specificity >= 0.90 unavailable)"


def main() -> None:
    args = parse_args()
    weights = args.weights.resolve()
    data = args.data.resolve()
    if not weights.is_file():
        raise FileNotFoundError(weights)
    if not data.is_file():
        raise FileNotFoundError(data)

    import torch
    from ultralytics import YOLO

    output_dir = (args.output_root / args.name).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(weights))
    standard = model.val(
        data=str(data),
        split=args.split,
        conf=0.001,
        iou=args.iou,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=0,
        plots=True,
        project=str(output_dir),
        name="ultralytics",
        exist_ok=True,
        verbose=True,
    )

    base, split_mapping = parse_data_yaml(data)
    image_dir = (base / split_mapping[args.split]).resolve()
    label_dir = image_dir.parent / "labels"
    cases: list[dict[str, object]] = []
    predictions = model.predict(
        source=str(image_dir),
        conf=min(THRESHOLDS),
        iou=args.iou,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        stream=True,
        verbose=False,
    )
    for result in predictions:
        height, width = result.orig_shape
        image_path = Path(result.path)
        predicted_boxes: list[tuple[float, float, float, float, float]] = []
        if result.boxes is not None:
            coordinates = result.boxes.xyxy.detach().cpu().numpy().tolist()
            confidences = result.boxes.conf.detach().cpu().numpy().tolist()
            predicted_boxes = [(*coords, float(confidence)) for coords, confidence in zip(coordinates, confidences)]
        cases.append(
            {
                "image": image_path.name,
                "ground_truth": yolo_boxes(label_dir / f"{image_path.stem}.txt", width, height),
                "predictions": predicted_boxes,
            }
        )

    rows = [threshold_metrics(cases, threshold, args.match_iou) for threshold in THRESHOLDS]
    chosen, rationale = choose_operating_point(rows)
    with (output_dir / "operating_points.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    report = {
        "schema_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(weights),
        "weights_sha256": file_sha256(weights),
        "data": str(data),
        "split": args.split,
        "case_count": len(cases),
        "device": torch.cuda.get_device_name(0) if str(args.device) != "cpu" and torch.cuda.is_available() else "cpu",
        "settings": {"imgsz": args.imgsz, "batch": args.batch, "nms_iou": args.iou, "match_iou": args.match_iou},
        "standard_detection_metrics": {
            "precision": float(standard.box.mp),
            "recall": float(standard.box.mr),
            "mAP50": float(standard.box.map50),
            "mAP50_95": float(standard.box.map),
        },
        "recommended_operating_point": chosen,
        "operating_point_rationale": rationale,
        "limitations": [
            "This is a technical held-out evaluation, not a prospective clinical validation.",
            "Historical model v4 previously saw exact duplicates and/or augmented relatives of some test images; its result is a contaminated reference baseline.",
            "Expert review remains required before any clinical-readiness claim.",
        ],
    }
    (output_dir / "evaluation_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
