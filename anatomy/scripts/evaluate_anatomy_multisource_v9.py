"""Run the one-time locked FracAtlas and GRAZ tests for Anatomy v9."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_CATALOGUE = ROOT / "anatomy/benchmarks/anatomy_sota_reference.json"
THRESHOLDS = (0.01, 0.02, 0.03, 0.05, 0.07, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)
IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}


def bootstrap_local_dependencies() -> None:
    cuda_dependencies = ROOT / "shared/pydeps_cuda"
    dependencies = ROOT / "shared/pydeps"
    if cuda_dependencies.is_dir():
        sys.path.insert(0, str(cuda_dependencies))
    if dependencies.is_dir():
        sys.path.append(str(dependencies))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "datasets/anatomy_multisource_v9_yolo",
    )
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="0")
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--match-iou", type=float, default=0.50)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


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


def label_for_image(image: Path) -> Path:
    parts = list(image.parts)
    image_indexes = [index for index, part in enumerate(parts) if part.lower() == "images"]
    if not image_indexes:
        raise ValueError(f"cannot infer YOLO label directory for {image}")
    parts[image_indexes[-1]] = "labels"
    return Path(*parts).with_suffix(".txt")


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
    candidates = sorted(
        (box for box in predictions if box[4] >= threshold),
        key=lambda box: box[4],
        reverse=True,
    )
    used: set[int] = set()
    true_positive = 0
    for prediction in candidates:
        matches = [
            (intersection_over_union(prediction, target), index)
            for index, target in enumerate(ground_truth)
            if index not in used
        ]
        if not matches:
            continue
        best_iou, best_index = max(matches)
        if best_iou >= match_iou:
            used.add(best_index)
            true_positive += 1
    return true_positive, len(candidates) - true_positive, len(ground_truth) - true_positive


def threshold_metrics(cases: list[dict[str, object]], threshold: float, match_iou: float) -> dict[str, float | int]:
    image_tp = image_fp = image_tn = image_fn = 0
    box_tp = box_fp = box_fn = normal_predictions = 0
    for case in cases:
        ground_truth = case["ground_truth"]
        predictions = case["predictions"]
        has_target = bool(ground_truth)
        has_prediction = any(box[4] >= threshold for box in predictions)
        if has_target and has_prediction:
            image_tp += 1
        elif has_target:
            image_fn += 1
        elif has_prediction:
            image_fp += 1
        else:
            image_tn += 1
        if not has_target:
            normal_predictions += sum(box[4] >= threshold for box in predictions)
        tp, fp, fn = match_boxes(ground_truth, predictions, threshold, match_iou)
        box_tp += tp
        box_fp += fp
        box_fn += fn
    sensitivity = safe_div(image_tp, image_tp + image_fn)
    specificity = safe_div(image_tn, image_tn + image_fp)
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
        "image_precision": safe_div(image_tp, image_tp + image_fp),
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
    bounded = [row for row in rows if row["specificity"] >= 0.90]
    if bounded:
        return max(
            bounded,
            key=lambda row: (row["sensitivity"], row["box_f2_iou50"], row["threshold"]),
        ), "max sensitivity with specificity >= 0.90"
    return max(
        rows,
        key=lambda row: (row["balanced_accuracy"], row["box_f2_iou50"]),
    ), "max balanced accuracy; specificity >= 0.90 unavailable"


def benchmark_comparison(
    cohort: str,
    detection: dict[str, float],
    catalogue: dict[str, object],
) -> dict[str, object]:
    references: list[dict[str, object]] = []
    for source in catalogue["cohorts"].get(cohort, []):
        row = dict(source)
        deltas: dict[str, float] = {}
        for metric in ("precision", "recall", "mAP50", "mAP50_95"):
            reference_value = row.get(metric)
            if reference_value is not None:
                deltas[metric] = detection[metric] - float(reference_value)
        row["candidate_minus_reference"] = deltas
        references.append(row)
    return {
        "status": catalogue["policy"]["claim_status"],
        "reason": catalogue["policy"]["reason"],
        "candidate_metrics": detection,
        "references": references,
    }


def render_sota_markdown(comparisons: dict[str, dict[str, object]]) -> str:
    lines = [
        "# Anatomy v9 literature benchmark comparison",
        "",
        "Status: **directional only — no state-of-the-art claim**.",
        "",
        "The candidate uses a deterministic patient-held-out GRAZ split and a separate frozen FracAtlas test cohort. "
        "Published numbers below use different splits and sometimes different label scopes, so deltas are descriptive only.",
        "",
    ]
    for cohort, comparison in comparisons.items():
        candidate = comparison["candidate_metrics"]
        lines.extend(
            [
                f"## {cohort}",
                "",
                (
                    f"Candidate locked test: precision {candidate['precision']:.4f}, recall {candidate['recall']:.4f}, "
                    f"mAP50 {candidate['mAP50']:.4f}, mAP50-95 {candidate['mAP50_95']:.4f}."
                ),
                "",
                "| Reference | Scope | mAP50 | Delta | mAP50-95 | Delta | Protocol match |",
                "|---|---|---:|---:|---:|---:|---|",
            ]
        )
        for reference in comparison["references"]:
            deltas = reference["candidate_minus_reference"]
            map50 = reference.get("mAP50")
            map5095 = reference.get("mAP50_95")
            map5095_text = f"{map5095:.4f}" if map5095 is not None else "n/a"
            map5095_delta_text = (
                f"{deltas['mAP50_95']:+.4f}" if map5095 is not None else "n/a"
            )
            source = reference["source"]
            name = reference["name"]
            lines.append(
                "| "
                f"[{name}]({source}) | {reference['metric_scope']} | "
                f"{map50:.4f} | {deltas['mAP50']:+.4f} | "
                f"{map5095_text} | {map5095_delta_text} | "
                f"{'yes' if reference['protocol_match'] else 'no'} |"
            )
        lines.extend(["", "Protocol notes:", ""])
        for reference in comparison["references"]:
            lines.append(f"- **{reference['name']}:** {reference['protocol']}")
        lines.append("")
    return "\n".join(lines) + "\n"


def cohort_configuration(dataset_audit: dict[str, object]) -> dict[str, dict[str, object]]:
    fracatlas = Path(dataset_audit["sources"]["fracatlas-v7"]["path"])
    graz = Path(dataset_audit["sources"]["grazpedwri-dx"]["path"])
    graz_manifest = json.loads((graz / "provenance_manifest.json").read_text(encoding="utf-8"))
    graz_test_images = [
        graz / Path(str(row["output_image"]))
        for row in graz_manifest
        if str(row.get("source_identity", "")).lower().startswith("graz_patient:")
        and str(row.get("assigned_split")) == "test"
    ]
    return {
        "fracatlas-v7": {
            "images": sorted(
                path for path in (fracatlas / "images/test").iterdir()
                if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
            ),
            "yaml": fracatlas / "data.yaml",
            "gates": {
                "detection_recall_min": 0.30,
                "map50_95_min": 0.1231,
                "operating_sensitivity_min": 0.72,
                "operating_specificity_min": 0.90,
            },
        },
        "grazpedwri-dx": {
            "images": sorted(graz_test_images),
            "yaml": None,
            "gates": {
                "detection_recall_min": 0.74,
                "map50_95_min": 0.44,
                "operating_sensitivity_min": 0.91,
                "operating_specificity_min": 0.90,
            },
        },
    }


def write_eval_yaml(output: Path, images: list[Path]) -> Path:
    image_list = output / "test_images.txt"
    image_list.write_text("\n".join(path.as_posix() for path in images) + "\n", encoding="utf-8")
    yaml_path = output / "test_data.yaml"
    yaml_path.write_text(
        "\n".join(
            [
                f"path: {output.as_posix()}",
                "train: test_images.txt",
                "val: test_images.txt",
                "test: test_images.txt",
                "names:",
                "  0: fracture",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return yaml_path


def evaluate_cohort(model, name: str, config: dict[str, object], output: Path, args: argparse.Namespace) -> dict[str, object]:
    images = config["images"]
    if not images:
        raise ValueError(f"no held-out images for {name}")
    output.mkdir(parents=True, exist_ok=False)
    data_yaml = config["yaml"] or write_eval_yaml(output, images)
    standard = model.val(
        data=str(data_yaml),
        split="test",
        conf=0.001,
        iou=args.iou,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=0,
        plots=True,
        project=str(output),
        name="ultralytics",
        exist_ok=True,
        verbose=True,
    )
    cases: list[dict[str, object]] = []
    predictions = model.predict(
        source=[str(path) for path in images],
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
        image = Path(result.path)
        label = label_for_image(image)
        if not label.is_file():
            raise FileNotFoundError(label)
        predicted_boxes: list[tuple[float, float, float, float, float]] = []
        if result.boxes is not None:
            coordinates = result.boxes.xyxy.detach().cpu().numpy().tolist()
            confidences = result.boxes.conf.detach().cpu().numpy().tolist()
            predicted_boxes = [
                (*coordinates_row, float(confidence))
                for coordinates_row, confidence in zip(coordinates, confidences)
            ]
        cases.append(
            {
                "ground_truth": yolo_boxes(label, width, height),
                "predictions": predicted_boxes,
            }
        )
    rows = [threshold_metrics(cases, threshold, args.match_iou) for threshold in THRESHOLDS]
    selected, rationale = choose_operating_point(rows)
    with (output / "operating_points.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    detection = {
        "precision": float(standard.box.mp),
        "recall": float(standard.box.mr),
        "mAP50": float(standard.box.map50),
        "mAP50_95": float(standard.box.map),
    }
    gates = config["gates"]
    gate_results = {
        "detection_recall": detection["recall"] >= gates["detection_recall_min"],
        "mAP50_95": detection["mAP50_95"] >= gates["map50_95_min"],
        "operating_sensitivity": selected["sensitivity"] >= gates["operating_sensitivity_min"],
        "operating_specificity": selected["specificity"] >= gates["operating_specificity_min"],
    }
    return {
        "cohort": name,
        "case_count": len(cases),
        "standard_detection_metrics": detection,
        "recommended_operating_point": selected,
        "operating_point_rationale": rationale,
        "predeclared_gates": gates,
        "gate_results": gate_results,
        "all_gates_passed": all(gate_results.values()),
    }


def main() -> None:
    args = parse_args()
    bootstrap_local_dependencies()
    import torch
    from ultralytics import YOLO

    run_dir = args.run_dir.resolve()
    dataset = args.dataset.resolve()
    weights = run_dir / "checkpoints/best.pt"
    if not weights.is_file():
        weights = run_dir / "trainer/weights/best.pt"
    if not weights.is_file():
        raise FileNotFoundError(weights)
    audit_path = dataset / "build_audit.json"
    if not audit_path.is_file():
        raise FileNotFoundError(audit_path)
    evaluation_root = run_dir / "evaluation"
    if any(evaluation_root.iterdir()):
        raise FileExistsError(f"locked evaluation directory is not empty: {evaluation_root}")

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if not BENCHMARK_CATALOGUE.is_file():
        raise FileNotFoundError(BENCHMARK_CATALOGUE)
    benchmark_catalogue = json.loads(BENCHMARK_CATALOGUE.read_text(encoding="utf-8"))
    model = YOLO(str(weights))
    reports: dict[str, dict[str, object]] = {}
    for name, config in cohort_configuration(audit).items():
        reports[name] = evaluate_cohort(
            model,
            name,
            config,
            evaluation_root / name,
            args,
        )
        (evaluation_root / name / "evaluation_summary.json").write_text(
            json.dumps(reports[name], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    comparisons = {
        name: benchmark_comparison(
            name,
            report["standard_detection_metrics"],
            benchmark_catalogue,
        )
        for name, report in reports.items()
    }
    for name, comparison in comparisons.items():
        reports[name]["literature_benchmarking"] = comparison
        (evaluation_root / name / "evaluation_summary.json").write_text(
            json.dumps(reports[name], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    (evaluation_root / "state_of_the_art_comparison.json").write_text(
        json.dumps(comparisons, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (evaluation_root / "STATE_OF_THE_ART_COMPARISON.md").write_text(
        render_sota_markdown(comparisons),
        encoding="utf-8",
    )
    summary = {
        "schema_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(weights),
        "weights_sha256": file_sha256(weights),
        "device": torch.cuda.get_device_name(0) if args.device != "cpu" and torch.cuda.is_available() else "cpu",
        "cohorts": reports,
        "literature_benchmarking": {
            "status": benchmark_catalogue["policy"]["claim_status"],
            "catalogue": str(BENCHMARK_CATALOGUE),
            "report": str(evaluation_root / "STATE_OF_THE_ART_COMPARISON.md"),
            "required_for_fair_claim": benchmark_catalogue["policy"]["required_for_fair_claim"],
        },
        "candidate_decision": (
            "eligible_for_clinician_review_not_auto_promotion"
            if all(report["all_gates_passed"] for report in reports.values())
            else "reject_or_revise"
        ),
        "limitations": audit["hard_limitations"],
    }
    (evaluation_root / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
