"""Run the one-time locked FracAtlas and GRAZ tests for Anatomy v9."""

from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import os
import sys
import time
import traceback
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
    parser.add_argument("--validation-only", action="store_true", help="Never open either held-out test cohort.")
    parser.add_argument("--validation-limit", type=int, default=0, help="Engineering smoke-test limit; 0 evaluates all validation images.")
    parser.add_argument("--operating-point-json", type=Path, help="Threshold frozen on the complete validation split.")
    args = parser.parse_args()
    if args.batch < 1 or args.validation_limit < 0:
        parser.error("batch must be positive and validation-limit must be nonnegative")
    if args.validation_limit and not args.validation_only:
        parser.error("a limited validation smoke test cannot qualify a locked test")
    if not args.validation_only and args.operating_point_json is None:
        parser.error("run --validation-only without a limit, then supply its --operating-point-json")
    return args


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    """Atomically expose status only after its complete JSON has been written."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def image_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def image_list_sha256(images: list[Path]) -> str:
    return hashlib.sha256("\n".join(image_key(path) for path in images).encode("utf-8")).hexdigest()


def prediction_chunks(images: list[Path], batch: int):
    if batch < 1:
        raise ValueError("batch must be positive")
    for start in range(0, len(images), batch):
        yield images[start:start + batch]


def validation_subset(images: list[Path], limit: int) -> list[Path]:
    if not limit or limit >= len(images):
        return images
    return [images[index * len(images) // limit] for index in range(limit)]


def prediction_protocol(args: argparse.Namespace) -> dict[str, object]:
    return {
        "version": 2,
        "implementation_sha256": file_sha256(Path(__file__)),
        "imgsz": args.imgsz,
        "batch": args.batch,
        "device": args.device,
        "nms_iou": args.iou,
        "match_iou": args.match_iou,
        "minimum_prediction_confidence": min(THRESHOLDS),
        "source": "text_manifest_LoadImagesAndVideos",
        "decoder": "OpenCV IMREAD_COLOR, matching the validation loader including uint16 conversion",
        "rect": False,
    }


def runtime_memory(device: str) -> dict[str, float | None]:
    import torch

    values: dict[str, float | None] = {"process_rss_mib": None, "available_ram_mib": None}
    try:
        import psutil

        values["process_rss_mib"] = round(psutil.Process().memory_info().rss / 2**20, 2)
        values["available_ram_mib"] = round(psutil.virtual_memory().available / 2**20, 2)
    except ImportError:
        pass
    if device != "cpu" and torch.cuda.is_available():
        values.update({
            "cuda_allocated_mib": round(torch.cuda.memory_allocated() / 2**20, 2),
            "cuda_reserved_mib": round(torch.cuda.memory_reserved() / 2**20, 2),
            "cuda_peak_allocated_mib": round(torch.cuda.max_memory_allocated() / 2**20, 2),
        })
    return values


def validate_operating_point(
    document: dict[str, object], weights_hash: str, audit_hash: str,
    images: list[Path], args: argparse.Namespace,
) -> float:
    if document.get("selection_split") != "validation" or not document.get("complete_validation"):
        raise ValueError("operating point must come from the complete validation split")
    checks = {
        "weights_sha256": weights_hash,
        "dataset_audit_sha256": audit_hash,
        "image_list_sha256": image_list_sha256(images),
        "case_count": len(images),
        "prediction_protocol": prediction_protocol(args),
    }
    for name, expected in checks.items():
        if document.get(name) != expected:
            raise ValueError(f"operating point provenance mismatch: {name}")
    threshold = float(document["threshold"])
    if threshold not in THRESHOLDS:
        raise ValueError("operating point threshold is outside the frozen grid")
    return threshold


def predict_bounded_cases(model, images: list[Path], output: Path, args: argparse.Namespace):
    """A Python list is one Ultralytics batch, regardless of its batch argument.

    A text manifest uses the disk loader, which honors batch, preserves paths,
    and decodes uint16 images exactly as validation does. PIL.convert('RGB')
    would clamp uint16 GRAZ images instead. stream=True alone is insufficient.
    """
    keys = [image_key(path) for path in images]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate image in evaluation cohort")
    cases: list[dict[str, object]] = []
    seen: set[str] = set()
    observed_batch_sizes: set[int] = set()
    started = time.monotonic()
    source_manifest = output / "prediction_images.txt"
    with source_manifest.open("x", encoding="utf-8") as handle:
        handle.write("\n".join(str(path.resolve()) for path in images) + "\n")

    def guard_batch(predictor) -> None:
        actual = len(predictor.batch[0])
        if not 0 < actual <= args.batch:
            raise RuntimeError(f"unsafe prediction batch: {actual} > {args.batch}")
        observed_batch_sizes.add(actual)
        available = runtime_memory(args.device).get("available_ram_mib")
        if available is not None and available < 512:
            raise RuntimeError("available RAM below 512 MiB; stopping safely before inference")

    model.add_callback("on_predict_batch_start", guard_batch)
    predictions = None
    try:
        predictions = model.predict(
            source=str(source_manifest), conf=min(THRESHOLDS), iou=args.iou,
            imgsz=args.imgsz, batch=args.batch, device=args.device,
            rect=False, stream=True, verbose=False, save=False,
        )
        expected = set(keys)
        with (output / "case_predictions.jsonl").open("x", encoding="utf-8") as handle:
            for result in predictions:
                image = Path(result.path)
                key = image_key(image)
                if key not in expected or key in seen:
                    raise ValueError(f"unexpected or duplicate prediction: {image}")
                label = label_for_image(image)
                if not label.is_file():
                    raise FileNotFoundError(label)
                height, width = result.orig_shape
                boxes = []
                if result.boxes is not None:
                    coordinates = result.boxes.xyxy.detach().cpu().tolist()
                    confidences = result.boxes.conf.detach().cpu().tolist()
                    if len(coordinates) != len(confidences):
                        raise ValueError("box/confidence length mismatch")
                    boxes = [(*row, float(confidence)) for row, confidence in zip(coordinates, confidences)]
                case = {"image": str(image), "ground_truth": yolo_boxes(label, width, height), "predictions": boxes}
                cases.append(case)
                handle.write(json.dumps(case) + "\n")
                seen.add(key)
                if len(cases) % args.batch and len(cases) != len(images):
                    continue
                handle.flush()
                memory = runtime_memory(args.device)
                progress = {
                    "stage": "predict", "completed": len(cases), "total": len(images),
                    "elapsed_seconds": round(time.monotonic() - started, 2),
                    "observed_batch_sizes": sorted(observed_batch_sizes), "memory": memory,
                }
                write_json(output / "progress.json", progress)
                if len(cases) == len(images) or len(cases) % (args.batch * 16) == 0:
                    print(json.dumps({"prediction_progress": progress}), flush=True)
    finally:
        if predictions is not None:
            predictions.close()
        model.callbacks["on_predict_batch_start"].remove(guard_batch)
    if seen != set(keys):
        raise ValueError("prediction loader skipped an evaluation image")
    if not observed_batch_sizes:
        raise ValueError("prediction batch guard did not run")
    telemetry = {
        "case_count": len(cases), "observed_batch_sizes": sorted(observed_batch_sizes),
        "max_actual_batch": max(observed_batch_sizes), "configured_batch": args.batch,
        "elapsed_seconds": round(time.monotonic() - started, 2), "memory": runtime_memory(args.device),
    }
    write_json(output / "prediction_telemetry.json", telemetry)
    return cases, telemetry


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


def evaluate_cohort(model, name: str, config: dict[str, object], output: Path, args: argparse.Namespace,
                    fixed_threshold: float | None = None) -> dict[str, object]:
    images = config["images"]
    if not images:
        raise ValueError(f"no held-out images for {name}")
    output.mkdir(parents=True, exist_ok=False)
    # Materialize the exact membership list for BOTH val() and predict().
    data_yaml = write_eval_yaml(output, images)
    role = config.get("role", "test")
    write_json(output / "progress.json", {"stage": "validate", "role": role, "total": len(images)})
    standard = model.val(
        data=str(data_yaml),
        split="val" if role == "validation" else "test",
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
    # Save independent detection metrics before the second phase. Cache release
    # is hygiene; the OOM fix is bounding the Python path list in predict().
    detection = {
        "precision": float(standard.box.mp),
        "recall": float(standard.box.mr),
        "mAP50": float(standard.box.map50),
        "mAP50_95": float(standard.box.map),
    }
    write_json(output / "detection_metrics.json", detection)
    del standard
    gc.collect()
    if args.device != "cpu":
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    model.predictor = None
    cases, telemetry = predict_bounded_cases(model, images, output, args)
    model.predictor = None
    gc.collect()
    if args.device != "cpu":
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    rows = [threshold_metrics(cases, threshold, args.match_iou) for threshold in THRESHOLDS]
    if role == "validation":
        selected, rationale = choose_operating_point(rows)
    else:
        if fixed_threshold is None:
            raise ValueError("test metrics require a threshold selected on validation")
        selected = next(row for row in rows if row["threshold"] == fixed_threshold)
        rationale = "fixed before this test run from the complete validation split; test sweep is exploratory only"
    with (output / "operating_points.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    gates = config.get("gates", {})
    gate_results = {
        "detection_recall": detection["recall"] >= gates["detection_recall_min"],
        "mAP50_95": detection["mAP50_95"] >= gates["map50_95_min"],
        "operating_sensitivity": selected["sensitivity"] >= gates["operating_sensitivity_min"],
        "operating_specificity": selected["specificity"] >= gates["operating_specificity_min"],
    } if gates else {}
    write_json(output / "progress.json", {"stage": "completed", "role": role, "completed": len(cases), "total": len(images)})
    return {
        "cohort": name,
        "role": role,
        "case_count": len(cases),
        "standard_detection_metrics": detection,
        "recommended_operating_point": selected,
        "operating_point_selected_on": "validation",
        "operating_point_rationale": rationale,
        "predeclared_gates": gates,
        "gate_results": gate_results,
        "all_gates_passed": all(gate_results.values()) if gates else None,
        "prediction_telemetry": telemetry,
    }


def main() -> None:
    args = parse_args()
    bootstrap_local_dependencies()
    import torch
    import ultralytics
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
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    validation_images = sorted(path for path in (dataset / "valid/images").iterdir()
                               if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES)
    expected_validation = int(audit["training_materialization"]["valid_images"])
    if len(validation_images) != expected_validation:
        raise ValueError("validation membership count differs from the audited dataset")
    if len(set(image_key(path) for path in validation_images)) != len(validation_images):
        raise ValueError("duplicate validation paths")
    weights_hash = file_sha256(weights)
    audit_hash = file_sha256(audit_path)
    fixed_threshold = None
    if args.validation_only:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        evaluation_root = run_dir / "validation_preflight" / timestamp
        selected_images = validation_subset(validation_images, args.validation_limit)
        configs = {"validation": {"images": selected_images, "role": "validation", "gates": {}}}
    else:
        operating_point = json.loads(args.operating_point_json.read_text(encoding="utf-8"))
        fixed_threshold = validate_operating_point(operating_point, weights_hash, audit_hash, validation_images, args)
        evaluation_root = run_dir / "evaluation"
        configs = cohort_configuration(audit)
        for name, config in configs.items():
            if len(config["images"]) != int(audit["source_counts"][f"{name}:test"]):
                raise ValueError(f"{name}: locked membership count differs from audit")
    if evaluation_root.exists() and any(evaluation_root.iterdir()):
        raise FileExistsError(f"evaluation directory is not empty; preserve the old attempt first: {evaluation_root}")
    evaluation_root.mkdir(parents=True, exist_ok=True)
    protocol = {
        "schema_version": 2, "started_at": datetime.now(timezone.utc).isoformat(),
        "role": "validation" if args.validation_only else "locked_test",
        "weights": str(weights), "weights_sha256": weights_hash,
        "dataset_audit_sha256": audit_hash, "prediction_protocol": prediction_protocol(args),
        "torch": torch.__version__, "ultralytics": ultralytics.__version__,
        "operating_point_source": str(args.operating_point_json) if args.operating_point_json else None,
        "operating_point_sha256": file_sha256(args.operating_point_json) if args.operating_point_json else None,
        "locked_threshold": fixed_threshold,
        "governance_note": "Protocol repaired after partial test detection metrics were already observed in failed technical attempts; not a prospectively preregistered independent evaluation. No model weights or cohort membership changed.",
    }
    write_json(evaluation_root / "protocol.json", protocol)
    print(json.dumps({"evaluation_root": str(evaluation_root), "protocol": protocol}), flush=True)
    if not BENCHMARK_CATALOGUE.is_file():
        raise FileNotFoundError(BENCHMARK_CATALOGUE)
    benchmark_catalogue = json.loads(BENCHMARK_CATALOGUE.read_text(encoding="utf-8"))
    reports: dict[str, dict[str, object]] = {}
    try:
        for name, config in configs.items():
            model = YOLO(str(weights))
            reports[name] = evaluate_cohort(model, name, config, evaluation_root / name, args, fixed_threshold)
            write_json(evaluation_root / name / "evaluation_summary.json", reports[name])
            del model
            gc.collect()
            if args.device != "cpu" and torch.cuda.is_available():
                torch.cuda.empty_cache()
    except BaseException:
        write_json(evaluation_root / "failure.json", {
            "failed_at": datetime.now(timezone.utc).isoformat(), "traceback": traceback.format_exc(),
            "status": "technical_failure_not_a_model_quality_result", "memory": runtime_memory(args.device),
        })
        raise
    if args.validation_only:
        report = reports["validation"]
        complete = len(selected_images) == len(validation_images) and args.validation_limit == 0
        summary = {"status": "complete_validation_preflight" if complete else "engineering_smoke_only",
                   "protocol": protocol, "validation": report}
        if complete:
            selection = {
                "selection_split": "validation", "complete_validation": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "case_count": len(validation_images), "image_list_sha256": image_list_sha256(validation_images),
                "weights_sha256": weights_hash, "dataset_audit_sha256": audit_hash,
                "prediction_protocol": prediction_protocol(args),
                "threshold": report["recommended_operating_point"]["threshold"],
                "rationale": report["operating_point_rationale"], "governance_note": protocol["governance_note"],
            }
            write_json(evaluation_root / "operating_point.json", selection)
        write_json(evaluation_root / "evaluation_summary.json", summary)
        print(json.dumps(summary, indent=2), flush=True)
        return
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
        "schema_version": 2,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(weights),
        "weights_sha256": file_sha256(weights),
        "protocol": protocol,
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
        "limitations": audit["hard_limitations"] + [protocol["governance_note"]],
    }
    (evaluation_root / "evaluation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
