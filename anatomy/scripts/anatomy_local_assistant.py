"""Governed local inference for the rejected FracAtlas v8 Anatomy candidate.

The workflow exists for engineering and expert review only. It intentionally
keeps the model in the candidate registry and never promotes it to an active
clinical-facing role.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
ANATOMY_ROOT = ROOT / "anatomy"
for dependency in (ROOT, ROOT / "shared", ROOT / "shared/pydeps", ROOT / "shared/pydeps_cuda"):
    if dependency.is_dir() and str(dependency) not in sys.path:
        sys.path.insert(0, str(dependency))

import cv2  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from ultralytics import YOLO  # noqa: E402

from medai_extensions.anatomy_input_guard_tools import (  # noqa: E402
    AnatomyInputGuardConfig,
    analyze_anatomy_input,
)
from model_registry import registry  # noqa: E402


CANDIDATE_ROLE = "anatomy_detection_experimental"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
DISCLAIMER = (
    "Experimental AI candidate only. Low localization recall was observed on held-out "
    "FracAtlas data. A qualified clinician must review the original image; no finding "
    "must never be treated as fracture exclusion."
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_case_ref(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(value or "").strip()).strip(".-")
    return cleaned[:64] or "ANATOMY-DEMO"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        config = json.load(handle)
    required = {"confidence_threshold", "iou_threshold", "imgsz", "max_detections"}
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"Missing Anatomy configuration keys: {missing}")
    return config


def list_images(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    return sorted(path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def create_session(output: Path, case_ref: str) -> dict[str, Path]:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    root = output / "scan_history" / safe_case_ref(case_ref) / timestamp
    paths = {
        "root": root,
        "originals": root / "originals",
        "annotated": root / "annotated",
        "heatmaps": root / "heatmaps",
        "panels": root / "review_panels",
        "summaries": root / "summaries",
        "logs": root / "run_logs",
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def predictions_from_result(result: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    boxes = getattr(result, "boxes", None)
    if boxes is None:
        return rows
    names = getattr(result, "names", {}) or {}
    xyxy = boxes.xyxy.detach().cpu().numpy()
    confidences = boxes.conf.detach().cpu().numpy()
    classes = boxes.cls.detach().cpu().numpy().astype(int)
    for coordinates, confidence, class_id in zip(xyxy, confidences, classes):
        x1, y1, x2, y2 = [float(value) for value in coordinates]
        rows.append(
            {
                "class_id": int(class_id),
                "class_name": str(names.get(int(class_id), "fracture")),
                "confidence": float(confidence),
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
            }
        )
    return sorted(rows, key=lambda row: row["confidence"], reverse=True)


def draw_annotated(image: np.ndarray, predictions: list[dict[str, Any]], guard_status: str) -> np.ndarray:
    output = image.copy()
    for prediction in predictions:
        x1, y1, x2, y2 = (int(round(prediction[key])) for key in ("x1", "y1", "x2", "y2"))
        cv2.rectangle(output, (x1, y1), (x2, y2), (0, 165, 255), 2)
        label = f"EXPERIMENTAL fracture {prediction['confidence'] * 100:.1f}%"
        cv2.putText(output, label, (max(0, x1), max(22, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 165, 255), 2, cv2.LINE_AA)
    banner = "EXPERIMENTAL / HUMAN REVIEW REQUIRED"
    cv2.rectangle(output, (0, 0), (output.shape[1], 34), (32, 24, 8), -1)
    cv2.putText(output, banner, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 210, 255), 2, cv2.LINE_AA)
    cv2.putText(output, f"Input guard: {guard_status}", (10, output.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    return output


def build_box_heatmap(image: np.ndarray, predictions: list[dict[str, Any]]) -> np.ndarray:
    heat = np.zeros(image.shape[:2], dtype=np.float32)
    for prediction in predictions:
        x1, y1, x2, y2 = (int(round(prediction[key])) for key in ("x1", "y1", "x2", "y2"))
        x1, x2 = sorted((max(0, x1), min(image.shape[1], x2)))
        y1, y2 = sorted((max(0, y1), min(image.shape[0], y2)))
        if x2 > x1 and y2 > y1:
            heat[y1:y2, x1:x2] = np.maximum(heat[y1:y2, x1:x2], prediction["confidence"])
    sigma = max(5.0, min(image.shape[:2]) / 24.0)
    heat = cv2.GaussianBlur(heat, (0, 0), sigmaX=sigma, sigmaY=sigma)
    if float(heat.max()) > 0:
        heat /= float(heat.max())
    colored = cv2.applyColorMap(np.uint8(heat * 255), cv2.COLORMAP_TURBO)
    return cv2.addWeighted(image, 0.62, colored, 0.38, 0)


def fit_tile(image: np.ndarray, width: int, height: int) -> np.ndarray:
    canvas = np.full((height, width, 3), 20, dtype=np.uint8)
    scale = min(width / image.shape[1], height / image.shape[0])
    resized = cv2.resize(image, (max(1, int(image.shape[1] * scale)), max(1, int(image.shape[0] * scale))))
    top = (height - resized.shape[0]) // 2
    left = (width - resized.shape[1]) // 2
    canvas[top : top + resized.shape[0], left : left + resized.shape[1]] = resized
    return canvas


def build_review_panel(
    original: np.ndarray,
    annotated: np.ndarray,
    heatmap: np.ndarray,
    predictions: list[dict[str, Any]],
    guard_status: str,
) -> np.ndarray:
    tile_width, tile_height = 520, 520
    left = fit_tile(original, tile_width, tile_height)
    middle = fit_tile(annotated, tile_width, tile_height)
    right = fit_tile(heatmap, tile_width, tile_height)
    panel = np.hstack([left, middle, right])
    footer = np.full((155, panel.shape[1], 3), 24, dtype=np.uint8)
    maximum = max((item["confidence"] for item in predictions), default=0.0) * 100
    lines = [
        "ANATOMY FRACTURE CANDIDATE - EXPERIMENTAL ONLY",
        f"Findings: {len(predictions)} | maximum uncalibrated confidence: {maximum:.2f}%",
        f"Technical guard: {guard_status} | body region: UNVERIFIED",
        "Known held-out limitation: sensitivity 0.7143 at threshold 0.05; no finding does not exclude fracture.",
        "Original | annotated candidate boxes | box-derived review heatmap",
    ]
    for index, line in enumerate(lines):
        color = (0, 210, 255) if index == 0 else (225, 225, 225)
        cv2.putText(footer, line, (18, 28 + index * 27), cv2.FONT_HERSHEY_SIMPLEX, 0.53, color, 1 if index else 2, cv2.LINE_AA)
    return np.vstack([panel, footer])


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(args: argparse.Namespace) -> int:
    config = load_config(args.config.resolve())
    model_name = registry.candidate_model_name(CANDIDATE_ROLE)
    registered_weight = registry.candidate_model_path(CANDIDATE_ROLE).resolve()
    weight = args.model.resolve() if args.model else registered_weight
    if not weight.is_file():
        raise FileNotFoundError(weight)
    images = list_images(args.input.resolve())
    if not images:
        raise FileNotFoundError(f"No supported raster images under {args.input}")

    case_ref = safe_case_ref(args.patient)
    session = create_session(args.output.resolve(), case_ref)
    guard = AnatomyInputGuardConfig(**config.get("input_guard", {}))
    model_hash = sha256_file(weight)
    manifest = {
        "schema_version": 1,
        "created_at": utc_now(),
        "lifecycle": "experimental_candidate_only",
        "candidate_role": CANDIDATE_ROLE,
        "candidate_model": model_name if weight == registered_weight else "CLI_OVERRIDE",
        "model_path": str(weight),
        "model_sha256": model_hash,
        "confidence_threshold": float(args.conf if args.conf is not None else config["confidence_threshold"]),
        "iou_threshold": float(args.iou if args.iou is not None else config["iou_threshold"]),
        "imgsz": int(args.imgsz if args.imgsz is not None else config["imgsz"]),
        "device": args.device,
        "source_image_count": len(images),
        "recommended_operating_point_source": "fracatlas_v8_context_yolo11s_test",
        "promotion_status": "DO_NOT_PROMOTE",
        "disclaimer": DISCLAIMER,
    }
    (session["root"] / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log_path = session["logs"] / "anatomy_assistant.log"

    def log(message: str) -> None:
        line = f"[{datetime.now().isoformat(timespec='seconds')}] {message}"
        print(line, flush=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    log(f"Loading experimental candidate {model_name}: {weight}")
    model = YOLO(str(weight))
    summary_rows: list[dict[str, Any]] = []
    finding_rows: list[dict[str, Any]] = []
    failures = 0
    for index, image_path in enumerate(images, 1):
        started = time.perf_counter()
        image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if image is None:
            failures += 1
            summary_rows.append({"case_id": f"{case_ref}-{index:04d}", "filename": image_path.name, "processing_status": "ERROR_UNREADABLE", "prediction_present": False, "finding_count": 0, "review_required": True})
            continue
        guard_result = analyze_anatomy_input(image, guard)
        try:
            result = model.predict(
                image,
                conf=manifest["confidence_threshold"],
                iou=manifest["iou_threshold"],
                imgsz=manifest["imgsz"],
                device=args.device,
                max_det=int(config["max_detections"]),
                verbose=False,
            )[0]
            predictions = predictions_from_result(result)
        except Exception as exc:
            failures += 1
            log(f"ERROR {image_path.name}: {type(exc).__name__}: {exc}")
            summary_rows.append({"case_id": f"{case_ref}-{index:04d}", "filename": image_path.name, "processing_status": "ERROR_INFERENCE", "processing_error": str(exc), "prediction_present": False, "finding_count": 0, "review_required": True})
            continue

        annotated = draw_annotated(image, predictions, guard_result.status)
        heatmap = build_box_heatmap(image, predictions)
        panel = build_review_panel(image, annotated, heatmap, predictions, guard_result.status)
        cv2.imwrite(str(session["originals"] / image_path.name), image)
        cv2.imwrite(str(session["annotated"] / image_path.name), annotated)
        cv2.imwrite(str(session["heatmaps"] / image_path.name), heatmap)
        cv2.imwrite(str(session["panels"] / image_path.name), panel)

        case_id = f"{case_ref}-{index:04d}"
        maximum = max((item["confidence"] for item in predictions), default=0.0) * 100.0
        summary = {
            "case_id": case_id,
            "filename": image_path.name,
            "processing_status": "OK",
            "prediction_present": bool(predictions),
            "finding_count": len(predictions),
            "max_confidence_percent": round(maximum, 4),
            "input_guard_status": guard_result.status,
            "input_guard_flagged": guard_result.flagged,
            "input_guard_reasons": ",".join(guard_result.reasons),
            "body_region_verified": False,
            "body_region_status": guard_result.region_status,
            "review_required": True,
            "model_name": manifest["candidate_model"],
            "model_sha256": model_hash,
            "elapsed_ms": round((time.perf_counter() - started) * 1000.0, 2),
            "disclaimer": DISCLAIMER,
        }
        summary_rows.append(summary)
        (session["summaries"] / f"{image_path.stem}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        for finding_index, prediction in enumerate(predictions, 1):
            finding_rows.append(
                {
                    "case_id": case_id,
                    "filename": image_path.name,
                    "finding_index": finding_index,
                    "class_name": prediction["class_name"],
                    "confidence_percent": round(prediction["confidence"] * 100.0, 4),
                    "x1": round(prediction["x1"], 2),
                    "y1": round(prediction["y1"], 2),
                    "x2": round(prediction["x2"], 2),
                    "y2": round(prediction["y2"], 2),
                }
            )
        log(f"{image_path.name}: findings={len(predictions)} max={maximum:.2f}% guard={guard_result.status}")

    summary_fields = [
        "case_id", "filename", "processing_status", "processing_error", "prediction_present",
        "finding_count", "max_confidence_percent", "input_guard_status", "input_guard_flagged",
        "input_guard_reasons", "body_region_verified", "body_region_status", "review_required",
        "model_name", "model_sha256", "elapsed_ms", "disclaimer",
    ]
    finding_fields = ["case_id", "filename", "finding_index", "class_name", "confidence_percent", "x1", "y1", "x2", "y2"]
    write_csv(session["root"] / "image_summary.csv", summary_rows, summary_fields)
    write_csv(session["root"] / "findings.csv", finding_rows, finding_fields)
    with pd.ExcelWriter(session["root"] / "Anatomy_Fracture_Experimental_Report.xlsx", engine="openpyxl") as writer:
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Image Summary", index=False)
        pd.DataFrame(finding_rows).to_excel(writer, sheet_name="Findings", index=False)
        pd.DataFrame([{key: value for key, value in manifest.items() if key != "disclaimer"}]).to_excel(writer, sheet_name="Run Manifest", index=False)
    outcome = {
        "processed": len(summary_rows) - failures,
        "failed": failures,
        "images_with_candidate_findings": sum(bool(row.get("prediction_present")) for row in summary_rows),
        "session": str(session["root"]),
        "status": "completed_experimental",
        "disclaimer": DISCLAIMER,
    }
    (session["root"] / "run_summary.json").write_text(json.dumps(outcome, indent=2), encoding="utf-8")
    log(f"Completed: {json.dumps(outcome)}")
    return 0 if outcome["processed"] else 4


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--patient", default="ANATOMY-DEMO")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--model", type=Path)
    parser.add_argument("--config", type=Path, default=ANATOMY_ROOT / "anatomy_local_assistant_config.json")
    parser.add_argument("--conf", type=float)
    parser.add_argument("--iou", type=float)
    parser.add_argument("--imgsz", type=int)
    return parser.parse_args()


def main() -> None:
    raise SystemExit(run(parse_args()))


if __name__ == "__main__":
    main()
