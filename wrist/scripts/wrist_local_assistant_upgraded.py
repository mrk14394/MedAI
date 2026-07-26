"""Wrist fracture local assistant, upgraded for clinical readability and CPU-friendly deployment.

This script keeps the existing MedAI local-assistant workflow:
- local YOLO model
- folder-based input/output
- custom box-derived heatmap

Upgrades added here are incremental only:
- stronger logging and fallback behavior
- improved custom heatmap normalization and stability checks
- structured clinical summaries
- patient/timestamp scan history support
- lightweight CPU-oriented preprocessing
- optional ONNX export hook
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional


SCRIPT_DIR = Path(__file__).resolve().parent
WRIST_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = WRIST_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    completed = subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    relaunch_with_expected_python()

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))

PYDEPS = SHARED_ROOT / "pydeps"
PYDEPS_CUDA = SHARED_ROOT / "pydeps_cuda"


def add_optional_dependency_path(path: Path) -> None:
    """Append optional local dependency folders without shadowing bundled packages."""
    try:
        if path.exists() and str(path) not in sys.path:
            sys.path.append(str(path))
    except Exception:
        pass


add_optional_dependency_path(PYDEPS)

from model_registry import registry as _model_registry
_ACTIVE_ROLE = "wrist_detection_primary"

import cv2
import numpy as np
import pandas as pd

add_optional_dependency_path(PYDEPS_CUDA)
from ultralytics import YOLO

from medai_extensions.gradcam_tools import (
    build_explainability_heatmap,
    compute_detection_attention_concentration,
)
from medai_extensions.heatmap_tools import (
    HeatmapConfig,
    HeatmapQuality,
    build_compact_heatmap,
    evaluate_heatmap_quality,
    render_classic_heatmap_overlay,
    render_heatmap_overlay,
    render_raw_heatmap,
)
from medai_extensions.performance_tools import (
    PerformanceConfig,
    export_yolo_to_onnx,
    optimize_cpu_runtime,
    prepare_image_for_inference,
    timed_call,
    write_json,
)
from medai_extensions.workflow_tools import WorkflowConfig, build_clinical_summary, build_scan_session
from medai_extensions.wrist_input_guard_tools import (
    WristInputGuardConfig,
    WristInputGuardResult,
    analyze_wrist_input,
)


# ============================================================
# Configuration
# ============================================================


@dataclass(frozen=True)
class RiskConfig:
    high_threshold: float = 60.0
    medium_threshold: float = 40.0
    low_threshold: float = 1.0


@dataclass(frozen=True)
class PostprocessConfig:
    enabled: bool = True
    method: str = "soft_nms"
    confidence_threshold: float = 0.15
    iou_threshold: float = 0.30
    soft_nms_sigma: float = 0.50
    soft_nms_score_threshold: float = 0.05
    wbf_iou_threshold: float = 0.35
    max_detections: int = 10


@dataclass(frozen=True)
class CalibrationConfig:
    enabled: bool = False
    method: str = "temperature_scaling"
    temperature: float = 1.5
    alpha: float = 1.0
    beta: float = 0.0


@dataclass(frozen=True)
class PipelineConfig:
    model_path: str = str(_model_registry.model_path(_ACTIVE_ROLE))
    input_folder: str = str(WRIST_ROOT / "inputs/wrist_images")
    output_folder: str = str(WRIST_ROOT / "outputs/wrist_results_upgraded")
    output_file: str = str(WRIST_ROOT / "outputs/wrist_results_upgraded/Wrist_Fracture_Local_Report_Upgraded.xlsx")
    metrics_file: str = str(WRIST_ROOT / "outputs/wrist_results_upgraded/Wrist_Fracture_Local_Metrics_Upgraded.json")
    config_file: str = str(WRIST_ROOT / "wrist_local_assistant_config.json")
    ground_truth_file: Optional[str] = None
    conf: float = 0.01
    iou: float = 0.70
    imgsz: int = 768
    device: str = "cpu"
    risk: RiskConfig = RiskConfig()
    postprocess: PostprocessConfig = PostprocessConfig()
    calibration: CalibrationConfig = CalibrationConfig()
    heatmap: HeatmapConfig = HeatmapConfig()
    performance: PerformanceConfig = PerformanceConfig()
    workflow: WorkflowConfig = WorkflowConfig(patient_id="WRIST-DEMO")
    input_guard: WristInputGuardConfig = WristInputGuardConfig()


RISK_STYLES = {
    "HIGH": {"label": "High-risk AI-assisted finding", "color": (0, 0, 255)},
    "MEDIUM": {"label": "Moderate-risk suggested finding", "color": (0, 165, 255)},
    "LOW": {"label": "Low-risk review-needed finding", "color": (0, 255, 255)},
    "NONE": {"label": "No AI-assisted finding; clinical review still required", "color": (0, 255, 0)},
}


# ============================================================
# Logging
# ============================================================


def make_logger(log_dir: str):
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    log_file = log_path / f"wrist_assistant_upgraded_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    def log(message: str) -> None:
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        print(line)
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    return log, str(log_file)


def resolve_model_backend_label(model_path: str) -> str:
    suffix = Path(model_path).suffix.lower()
    if suffix == ".onnx":
        return "onnx"
    if suffix in {".pt", ".pth"}:
        return "pytorch"
    return "unknown"


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ============================================================
# Config loading
# ============================================================


def load_runtime_config(base: PipelineConfig) -> PipelineConfig:
    config_path = Path(base.config_file)
    if not config_path.exists():
        return base

    with config_path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)

    risk_raw = raw.get("risk", {})
    post_raw = raw.get("postprocess", {})
    cal_raw = raw.get("calibration", {})
    heat_raw = raw.get("heatmap", {})
    perf_raw = raw.get("performance", {})
    workflow_raw = raw.get("workflow", {})
    guard_raw = raw.get("input_guard", {})

    merged = asdict(base)
    merged.update({k: v for k, v in raw.items() if k not in {"risk", "postprocess", "calibration", "heatmap", "performance", "workflow", "input_guard"} and not k.startswith("_")})
    # Ensure model_path always resolves from registry if JSON key is absent or file missing.
    _raw_model_path = str(merged.get("model_path", "")).strip()
    if not _raw_model_path or not Path(_raw_model_path).exists():
        merged["model_path"] = str(_model_registry.model_path(_ACTIVE_ROLE))
    merged["risk"] = RiskConfig(
        high_threshold=float(risk_raw.get("high_threshold", base.risk.high_threshold)),
        medium_threshold=float(risk_raw.get("medium_threshold", base.risk.medium_threshold)),
        low_threshold=float(risk_raw.get("low_threshold", base.risk.low_threshold)),
    )
    merged["postprocess"] = PostprocessConfig(
        enabled=bool(post_raw.get("enabled", base.postprocess.enabled)),
        method=str(post_raw.get("method", base.postprocess.method)),
        confidence_threshold=float(post_raw.get("confidence_threshold", base.postprocess.confidence_threshold)),
        iou_threshold=float(post_raw.get("iou_threshold", base.postprocess.iou_threshold)),
        soft_nms_sigma=float(post_raw.get("soft_nms_sigma", base.postprocess.soft_nms_sigma)),
        soft_nms_score_threshold=float(post_raw.get("soft_nms_score_threshold", base.postprocess.soft_nms_score_threshold)),
        wbf_iou_threshold=float(post_raw.get("wbf_iou_threshold", base.postprocess.wbf_iou_threshold)),
        max_detections=int(post_raw.get("max_detections", base.postprocess.max_detections)),
    )
    merged["calibration"] = CalibrationConfig(
        enabled=bool(cal_raw.get("enabled", base.calibration.enabled)),
        method=str(cal_raw.get("method", base.calibration.method)),
        temperature=float(cal_raw.get("temperature", base.calibration.temperature)),
        alpha=float(cal_raw.get("alpha", base.calibration.alpha)),
        beta=float(cal_raw.get("beta", base.calibration.beta)),
    )
    merged["heatmap"] = HeatmapConfig(
        enabled=bool(heat_raw.get("enabled", base.heatmap.enabled)),
        lower_percentile=float(heat_raw.get("lower_percentile", base.heatmap.lower_percentile)),
        upper_percentile=float(heat_raw.get("upper_percentile", base.heatmap.upper_percentile)),
        edge_margin_ratio=float(heat_raw.get("edge_margin_ratio", base.heatmap.edge_margin_ratio)),
        gaussian_divisor=float(heat_raw.get("gaussian_divisor", base.heatmap.gaussian_divisor)),
        overlay_alpha=float(heat_raw.get("overlay_alpha", base.heatmap.overlay_alpha)),
        stability_check_enabled=bool(heat_raw.get("stability_check_enabled", base.heatmap.stability_check_enabled)),
        stability_rotation_deg=float(heat_raw.get("stability_rotation_deg", base.heatmap.stability_rotation_deg)),
        stability_brightness_shift=float(heat_raw.get("stability_brightness_shift", base.heatmap.stability_brightness_shift)),
        stability_translation_ratio=float(heat_raw.get("stability_translation_ratio", base.heatmap.stability_translation_ratio)),
        stability_threshold=float(heat_raw.get("stability_threshold", base.heatmap.stability_threshold)),
        explainability_mode=str(heat_raw.get("explainability_mode", base.heatmap.explainability_mode)),
        render_mode=str(heat_raw.get("render_mode", base.heatmap.render_mode)),
        quantize_levels=int(heat_raw.get("quantize_levels", base.heatmap.quantize_levels)),
        min_visible_intensity=float(heat_raw.get("min_visible_intensity", base.heatmap.min_visible_intensity)),
        background_dimming=float(heat_raw.get("background_dimming", base.heatmap.background_dimming)),
        contour_threshold=float(heat_raw.get("contour_threshold", base.heatmap.contour_threshold)),
        contour_thickness=int(heat_raw.get("contour_thickness", base.heatmap.contour_thickness)),
        color_map=str(heat_raw.get("color_map", base.heatmap.color_map)),
        max_sigma_fraction=float(heat_raw.get("max_sigma_fraction", base.heatmap.max_sigma_fraction)),
        gradcam_target_layer=int(heat_raw.get("gradcam_target_layer", base.heatmap.gradcam_target_layer)),
    )
    merged["performance"] = PerformanceConfig(
        cpu_mode=bool(perf_raw.get("cpu_mode", base.performance.cpu_mode)),
        prefer_onnx=bool(perf_raw.get("prefer_onnx", base.performance.prefer_onnx)),
        enable_resize=bool(perf_raw.get("enable_resize", base.performance.enable_resize)),
        max_dimension=int(perf_raw.get("max_dimension", base.performance.max_dimension)),
        normalize_contrast=bool(perf_raw.get("normalize_contrast", base.performance.normalize_contrast)),
        save_raw_heatmap=bool(perf_raw.get("save_raw_heatmap", base.performance.save_raw_heatmap)),
        export_onnx_on_demand=bool(perf_raw.get("export_onnx_on_demand", base.performance.export_onnx_on_demand)),
        onnx_path=str(perf_raw.get("onnx_path", base.performance.onnx_path)),
        quantize_onnx=bool(perf_raw.get("quantize_onnx", base.performance.quantize_onnx)),
    )
    merged["workflow"] = WorkflowConfig(
        patient_id=str(workflow_raw.get("patient_id", base.workflow.patient_id)),
        enable_scan_history=bool(workflow_raw.get("enable_scan_history", base.workflow.enable_scan_history)),
        review_on_any_finding=bool(workflow_raw.get("review_on_any_finding", base.workflow.review_on_any_finding)),
        review_on_unstable_attention=bool(workflow_raw.get("review_on_unstable_attention", base.workflow.review_on_unstable_attention)),
        suggested_next_step=str(workflow_raw.get("suggested_next_step", base.workflow.suggested_next_step)),
    )
    merged["input_guard"] = WristInputGuardConfig(
        enabled=bool(guard_raw.get("enabled", base.input_guard.enabled)),
        minimum_short_side=int(guard_raw.get("minimum_short_side", base.input_guard.minimum_short_side)),
        minimum_dynamic_range=float(guard_raw.get("minimum_dynamic_range", base.input_guard.minimum_dynamic_range)),
        colorfulness_threshold=float(guard_raw.get("colorfulness_threshold", base.input_guard.colorfulness_threshold)),
        mean_saturation_threshold=float(guard_raw.get("mean_saturation_threshold", base.input_guard.mean_saturation_threshold)),
        high_saturation_ratio_threshold=float(guard_raw.get("high_saturation_ratio_threshold", base.input_guard.high_saturation_ratio_threshold)),
        minimum_aspect_ratio=float(guard_raw.get("minimum_aspect_ratio", base.input_guard.minimum_aspect_ratio)),
        maximum_aspect_ratio=float(guard_raw.get("maximum_aspect_ratio", base.input_guard.maximum_aspect_ratio)),
    )
    return PipelineConfig(**merged)


# ============================================================
# Basic helpers
# ============================================================


def image_files(input_folder: str) -> list[str]:
    valid_ext = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
    if not os.path.exists(input_folder):
        os.makedirs(input_folder, exist_ok=True)
        return []
    return sorted(f for f in os.listdir(input_folder) if f.lower().endswith(valid_ext))


def confidence_to_percent(pred: dict) -> float:
    return round(float(pred.get("confidence", 0.0)) * 100.0, 2)


def classify_risk(confidence_pct: float, risk: RiskConfig) -> str:
    if confidence_pct >= risk.high_threshold:
        return "HIGH"
    if confidence_pct >= risk.medium_threshold:
        return "MEDIUM"
    if confidence_pct >= risk.low_threshold:
        return "LOW"
    return "NONE"


def box_from_prediction(pred: dict, image_shape: tuple[int, int, int]) -> tuple[int, int, int, int]:
    height, width = image_shape[:2]
    x_center, y_center = float(pred["x"]), float(pred["y"])
    box_w, box_h = float(pred["width"]), float(pred["height"])
    x1 = max(0, int(round(x_center - box_w / 2)))
    y1 = max(0, int(round(y_center - box_h / 2)))
    x2 = min(width - 1, int(round(x_center + box_w / 2)))
    y2 = min(height - 1, int(round(y_center + box_h / 2)))
    return x1, y1, x2, y2


def iou(pred_a: dict, pred_b: dict) -> float:
    ax1, ay1, ax2, ay2 = box_from_prediction(pred_a, (10_000, 10_000, 3))
    bx1, by1, bx2, by2 = box_from_prediction(pred_b, (10_000, 10_000, 3))
    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)
    inter_w = max(0, inter_x2 - inter_x1)
    inter_h = max(0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0 else 0.0


def filter_by_confidence(predictions: list[dict], threshold: float) -> list[dict]:
    if threshold <= 0:
        return list(predictions)
    return [pred for pred in predictions if float(pred.get("confidence", 0.0)) >= threshold]


# ============================================================
# Postprocess and calibration
# ============================================================


def hard_nms(predictions: list[dict], iou_threshold: float, max_detections: int) -> list[dict]:
    remaining = sorted(predictions, key=lambda pred: float(pred.get("confidence", 0.0)), reverse=True)
    kept: list[dict] = []
    while remaining and len(kept) < max_detections:
        current = remaining.pop(0)
        kept.append(current)
        remaining = [candidate for candidate in remaining if iou(current, candidate) < iou_threshold]
    return kept


def soft_nms(predictions: list[dict], config: PostprocessConfig) -> list[dict]:
    candidates = [dict(pred) for pred in predictions]
    kept: list[dict] = []
    while candidates and len(kept) < config.max_detections:
        candidates.sort(key=lambda pred: float(pred.get("confidence", 0.0)), reverse=True)
        current = candidates.pop(0)
        kept.append(current)
        updated: list[dict] = []
        for candidate in candidates:
            overlap = iou(current, candidate)
            score = float(candidate.get("confidence", 0.0))
            if overlap >= config.iou_threshold:
                score *= math.exp(-((overlap ** 2) / max(config.soft_nms_sigma, 1e-6)))
            if score >= config.soft_nms_score_threshold:
                cloned = dict(candidate)
                cloned["confidence"] = score
                updated.append(cloned)
        candidates = updated
    return kept


def weighted_box_fusion(predictions: list[dict], config: PostprocessConfig) -> list[dict]:
    remaining = sorted(predictions, key=lambda pred: float(pred.get("confidence", 0.0)), reverse=True)
    fused: list[dict] = []
    while remaining and len(fused) < config.max_detections:
        anchor = remaining.pop(0)
        cluster = [anchor]
        next_remaining = []
        for candidate in remaining:
            if iou(anchor, candidate) >= config.wbf_iou_threshold:
                cluster.append(candidate)
            else:
                next_remaining.append(candidate)
        total_weight = sum(max(float(pred.get("confidence", 0.0)), 1e-6) for pred in cluster)
        fused.append(
            {
                "x": sum(float(pred["x"]) * float(pred["confidence"]) for pred in cluster) / total_weight,
                "y": sum(float(pred["y"]) * float(pred["confidence"]) for pred in cluster) / total_weight,
                "width": sum(float(pred["width"]) * float(pred["confidence"]) for pred in cluster) / total_weight,
                "height": sum(float(pred["height"]) * float(pred["confidence"]) for pred in cluster) / total_weight,
                "confidence": sum(float(pred["confidence"]) for pred in cluster) / len(cluster),
                "class": cluster[0].get("class", 0),
            }
        )
        remaining = next_remaining
    return fused


def postprocess_predictions(predictions: list[dict], config: PostprocessConfig, log: Callable[[str], None]) -> list[dict]:
    if not config.enabled:
        return predictions
    filtered = filter_by_confidence(predictions, config.confidence_threshold)
    method = config.method.lower()
    if method == "hard_nms":
        result = hard_nms(filtered, config.iou_threshold, config.max_detections)
    elif method == "weighted_box_fusion":
        result = weighted_box_fusion(filtered, config)
    else:
        method = "soft_nms"
        result = soft_nms(filtered, config)
    log(f"[POSTPROCESS] method={method} | boxes={len(predictions)}->{len(result)} | conf_threshold={config.confidence_threshold:.3f}")
    return result


def clamp_probability(score: float) -> float:
    return min(max(float(score), 1e-6), 1.0 - 1e-6)


def probability_to_logit(score: float) -> float:
    probability = clamp_probability(score)
    return math.log(probability / (1.0 - probability))


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))


def calibrate_predictions(predictions: list[dict], config: CalibrationConfig, log: Callable[[str], None]) -> list[dict]:
    if not config.enabled or not predictions:
        return predictions
    method = config.method.lower()
    raw_scores = [float(pred.get("confidence", 0.0)) for pred in predictions]
    calibrated_scores: list[float] = []
    for score in raw_scores:
        if method == "platt_scaling":
            calibrated = sigmoid((config.alpha * probability_to_logit(score)) + config.beta)
        else:
            method = "temperature_scaling"
            calibrated = sigmoid(probability_to_logit(score) / max(config.temperature, 1e-6))
        calibrated_scores.append(calibrated)

    updated = []
    for pred, calibrated in zip(predictions, calibrated_scores):
        cloned = dict(pred)
        cloned["raw_confidence"] = float(pred.get("confidence", 0.0))
        cloned["confidence"] = calibrated
        cloned["calibration_method"] = method
        updated.append(cloned)

    log(f"[CALIBRATION] method={method} | mean={sum(raw_scores)/len(raw_scores):.3f}->{sum(calibrated_scores)/len(calibrated_scores):.3f}")
    return updated


# ============================================================
# Visualization
# ============================================================


def draw_text_shadow(
    image: np.ndarray,
    text: str,
    anchor: tuple[int, int],
    color: tuple[int, int, int] = (255, 255, 255),
    scale: float = 0.48,
    thickness: int = 1,
) -> None:
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), max(thickness + 2, 2), cv2.LINE_AA)
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def place_text_top_left(image: np.ndarray, text: str, line_index: int, scale: float = 0.48) -> None:
    draw_text_shadow(image, text, (16, 24 + line_index * 18), scale=scale)


def region_from_prediction(pred: dict, image_shape: tuple[int, int, int]) -> str:
    height, width = image_shape[:2]
    x_norm = float(pred.get("x", 0.0)) / max(width, 1)
    y_norm = float(pred.get("y", 0.0)) / max(height, 1)
    horizontal = "left" if x_norm < 0.33 else "right" if x_norm > 0.66 else "central"
    vertical = "upper" if y_norm < 0.33 else "lower" if y_norm > 0.66 else "mid"
    return f"{vertical}-{horizontal} wrist region"


def finding_text_from_risk(risk_level: str) -> str:
    if risk_level == "HIGH":
        return "High-confidence possible wrist fracture finding"
    if risk_level == "MEDIUM":
        return "Possible wrist fracture finding"
    if risk_level == "LOW":
        return "Low-confidence wrist fracture finding"
    return "No AI-assisted fracture finding"


def annotate_image(
    image: np.ndarray,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    heatmap: np.ndarray,
    input_guard: WristInputGuardResult,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    annotated = image.copy()
    sorted_predictions = sorted(predictions, key=lambda item: float(item.get("confidence", 0.0)), reverse=True)
    for index, pred in enumerate(sorted_predictions, start=1):
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        if risk_level == "NONE":
            continue
        x1, y1, x2, y2 = box_from_prediction(pred, annotated.shape)
        style = RISK_STYLES[risk_level]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), style["color"], 2)
        draw_text_shadow(annotated, f"#{index} {risk_level} {conf_pct:.1f}%", (x1, max(20, y1 - 6)), scale=0.44)

    max_confidence = max((confidence_to_percent(pred) for pred in sorted_predictions), default=0.0)
    overall_risk = classify_risk(max_confidence, config.risk)
    raw_heatmap = render_raw_heatmap(heatmap, config.heatmap)
    has_heatmap_signal = bool(heatmap.size and float(np.max(heatmap)) > 0.0)
    if has_heatmap_signal:
        heatmap_overlay = render_heatmap_overlay(annotated, heatmap, config.heatmap)
        explainability_label = "box-derived attention"
    else:
        heatmap_overlay = image.copy()
        explainability_label = "no model attention generated"

    place_text_top_left(annotated, f"Overall: {RISK_STYLES[overall_risk]['label']}", 0, scale=0.43)
    place_text_top_left(annotated, f"Confidence: {max_confidence:.2f}% | Findings: {len(sorted_predictions)}", 1, scale=0.43)
    place_text_top_left(annotated, f"Attention Stability: {quality.stability_label} ({quality.stability_score:.2f})", 2, scale=0.43)
    place_text_top_left(annotated, "AI-assisted only; clinician review required", 3, scale=0.40)

    if quality.review_needed:
        draw_text_shadow(annotated, "ATTENTION UNSTABLE", (16, 24 + 4 * 18), color=(255, 255, 255), scale=0.52, thickness=1)

    if input_guard.flagged:
        draw_text_shadow(
            annotated,
            "INPUT DOMAIN REVIEW: " + ", ".join(input_guard.reasons),
            (16, 24 + 5 * 18),
            color=(0, 165, 255),
            scale=0.44,
            thickness=1,
        )

    place_text_top_left(heatmap_overlay, f"Explainability: {explainability_label}", 0, scale=0.43)
    if has_heatmap_signal:
        place_text_top_left(heatmap_overlay, "Attention aid only; not fracture segmentation", 1, scale=0.40)
    else:
        place_text_top_left(heatmap_overlay, "No retained finding; image/context review still required", 1, scale=0.40)
    return annotated, heatmap_overlay, raw_heatmap


def build_gradcam_review_overlay(
    image: np.ndarray,
    heatmap: np.ndarray,
    mode_used: str,
    warning: str | None,
    overlay_alpha: float,
) -> tuple[np.ndarray, str]:
    """Render only a genuine detector Grad-CAM signal; never disguise fallback as Grad-CAM."""
    if mode_used == "gradcam" and heatmap.size and float(np.max(heatmap)) > 0.0:
        overlay = render_classic_heatmap_overlay(image, heatmap, max(float(overlay_alpha), 0.45))
        label = "Detection-conditioned Grad-CAM"
        place_text_top_left(overlay, "Explainability: detection-conditioned Grad-CAM", 0, scale=0.43)
        place_text_top_left(overlay, "Gradient-based attention aid; not fracture segmentation", 1, scale=0.40)
        return overlay, label
    overlay = image.copy()
    label = "Grad-CAM attention (unavailable / no signal)"
    place_text_top_left(overlay, "Grad-CAM: unavailable or no retained finding", 0, scale=0.43)
    if warning:
        place_text_top_left(overlay, warning[:72], 1, scale=0.36)
    else:
        place_text_top_left(overlay, "No gradient heatmap generated", 1, scale=0.40)
    return overlay, label


def _fit_review_tile(image: np.ndarray, width: int, height: int) -> np.ndarray:
    interpolation = cv2.INTER_AREA if image.shape[0] > height else cv2.INTER_CUBIC
    return cv2.resize(image, (width, height), interpolation=interpolation)


def _draw_summary_card(
    width: int,
    height: int,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    input_guard: WristInputGuardResult,
) -> np.ndarray:
    card = np.full((height, width, 3), (26, 29, 33), dtype=np.uint8)
    max_confidence = max((confidence_to_percent(pred) for pred in predictions), default=0.0)
    overall_risk = classify_risk(max_confidence, config.risk)
    accent = RISK_STYLES[overall_risk]["color"]
    cv2.rectangle(card, (0, 0), (max(8, width // 70), height), accent, -1)
    margin = max(22, width // 24)
    title_scale = max(0.58, min(0.90, width / 820.0))
    body_scale = max(0.45, min(0.66, width / 1050.0))
    line_gap = max(28, int(38 * body_scale / 0.55))
    y = max(46, int(58 * title_scale / 0.72))
    status_title = "No AI-assisted finding" if overall_risk == "NONE" else RISK_STYLES[overall_risk]["label"]
    draw_text_shadow(card, status_title, (margin, y), color=accent, scale=title_scale, thickness=2)
    y += int(line_gap * 1.45)
    input_text = "PASS" if not input_guard.flagged else "REVIEW INPUT"
    rows = [
        f"Retained findings: {len(predictions)}",
        f"Maximum confidence: {max_confidence:.2f}%",
        f"Attention stability: {quality.stability_label} ({quality.stability_score:.2f})",
        f"Input-domain check: {input_text}",
        "Explainability: box-derived attention aid" if predictions else "Explainability: no model attention generated",
    ]
    for row in rows:
        draw_text_shadow(card, row, (margin, y), scale=body_scale)
        y += line_gap
    if input_guard.flagged:
        reasons = ", ".join(input_guard.reasons)
        draw_text_shadow(card, f"Reason: {reasons[:64]}", (margin, y), color=(0, 165, 255), scale=max(0.40, body_scale - 0.05))
        y += line_gap
    divider_y = min(height - 105, y + max(8, line_gap // 2))
    cv2.line(card, (margin, divider_y), (width - margin, divider_y), (85, 92, 100), 1, cv2.LINE_AA)
    draw_text_shadow(card, "Review the original radiograph and clinical context.", (margin, min(height - 58, divider_y + line_gap)), scale=max(0.40, body_scale - 0.04))
    draw_text_shadow(card, "AI-assisted review only - not an autonomous diagnosis.", (margin, min(height - 24, divider_y + 2 * line_gap)), color=(190, 200, 210), scale=max(0.38, body_scale - 0.07))
    return card


def build_review_panel(
    original: np.ndarray,
    annotated: np.ndarray,
    non_gradcam_overlay: np.ndarray,
    gradcam_overlay: Optional[np.ndarray] = None,
    gradcam_label: str = "Detection-conditioned Grad-CAM",
    predictions: Optional[list[dict]] = None,
    config: Optional[PipelineConfig] = None,
    quality: Optional[HeatmapQuality] = None,
    input_guard: Optional[WristInputGuardResult] = None,
) -> np.ndarray:
    """Create the Brain-style 2x2 original/detection/dual-explainability record."""
    predictions = predictions or []
    config = config or PipelineConfig()
    quality = quality or HeatmapQuality(0.0, 0.0, 1.0, "NOT_EVALUATED", True)
    input_guard = input_guard or analyze_wrist_input(original, config.input_guard)
    gradcam_overlay = gradcam_overlay if gradcam_overlay is not None else original.copy()
    target_height = min(max(original.shape[0], 640), 960)
    target_width = max(480, int(round(original.shape[1] * target_height / max(original.shape[0], 1))))
    tiles = [
        ("Original wrist radiograph", _fit_review_tile(original, target_width, target_height)),
        ("AI finding / bounding boxes", _fit_review_tile(annotated, target_width, target_height)),
        ("Non-GradCAM (box-derived)", _fit_review_tile(non_gradcam_overlay, target_width, target_height)),
        (gradcam_label, _fit_review_tile(gradcam_overlay, target_width, target_height)),
    ]
    title_height, gap = 34, 8
    panel = np.full((2 * (target_height + title_height) + 3 * gap, 2 * target_width + 3 * gap, 3), 24, dtype=np.uint8)
    for index, (label, tile) in enumerate(tiles):
        row, col = divmod(index, 2)
        x = gap + col * (target_width + gap)
        y = gap + row * (target_height + title_height + gap)
        panel[y:y + title_height, x:x + target_width] = (31, 41, 55)
        cv2.putText(panel, label, (x + 10, y + 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 247, 250), 1, cv2.LINE_AA)
        panel[y + title_height:y + title_height + target_height, x:x + target_width] = tile
    return panel


# ============================================================
# Inference
# ============================================================


def build_predictions_from_result(result, meta: dict) -> list[dict]:
    predictions: list[dict] = []
    if result.boxes is None:
        return predictions

    scale_x = float(meta.get("scale_x", 1.0))
    scale_y = float(meta.get("scale_y", 1.0))
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].detach().cpu().numpy().tolist()
        conf = float(box.conf[0].detach().cpu().item())
        predictions.append(
            {
                "x": ((x1 + x2) / 2.0) * scale_x,
                "y": ((y1 + y2) / 2.0) * scale_y,
                "width": (x2 - x1) * scale_x,
                "height": (y2 - y1) * scale_y,
                "confidence": conf,
            }
        )
    return predictions


def run_model_predict(model: YOLO, image: np.ndarray, config: PipelineConfig, device: str):
    processed, meta = prepare_image_for_inference(image, config.performance)
    meta["scale_x"] = image.shape[1] / max(processed.shape[1], 1)
    meta["scale_y"] = image.shape[0] / max(processed.shape[0], 1)
    results = model.predict(processed, conf=config.conf, iou=config.iou, imgsz=config.imgsz, device=device, verbose=False)
    return build_predictions_from_result(results[0], meta), meta


def run_local_inference(model: YOLO, image: np.ndarray, config: PipelineConfig, log: Callable[[str], None]) -> tuple[list[dict], dict]:
    preferred_device = "cpu" if config.performance.cpu_mode else config.device
    try:
        (predictions, meta), elapsed_ms = timed_call(run_model_predict, model, image, config, preferred_device)
        log(f"[INFERENCE] device={preferred_device} | time_ms={elapsed_ms} | resized={meta['resize_applied']} | shape={meta['resized_shape']}")
        return predictions, meta
    except Exception as exc:
        if preferred_device == "cpu":
            raise
        log(f"[WARN] device={preferred_device} failed, retrying on CPU: {exc}")
        (predictions, meta), elapsed_ms = timed_call(run_model_predict, model, image, config, "cpu")
        log(f"[INFERENCE] device=cpu | time_ms={elapsed_ms} | resized={meta['resize_applied']} | shape={meta['resized_shape']}")
        return predictions, meta


def make_stability_predictor(model: YOLO, config: PipelineConfig) -> Callable[[np.ndarray], list[dict]]:
    def predictor(image_variant: np.ndarray) -> list[dict]:
        # Stability check always runs on CPU — lightweight augmented variants, no GPU needed
        try:
            predictions, _ = run_model_predict(model, image_variant, config, "cpu" if config.performance.cpu_mode else config.device)
        except Exception:
            predictions, _ = run_model_predict(model, image_variant, config, "cpu")
        predictions = postprocess_predictions(predictions, config.postprocess, lambda _message: None)
        predictions = calibrate_predictions(predictions, config.calibration, lambda _message: None)
        return predictions

    return predictor


# ============================================================
# Metrics and outputs
# ============================================================


def prediction_rows(
    filename: str,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    patient_id: str,
    timestamp: str,
    image_shape: tuple[int, int, int],
) -> list[dict]:
    if not predictions:
        summary = build_clinical_summary(
            finding_text="No AI-assisted fracture finding",
            location_text="No model region highlighted",
            confidence_pct=0.0,
            attention_label=quality.stability_label,
            attention_score=quality.stability_score,
            risk_level="NONE",
            review_needed=True,
            next_step=config.workflow.suggested_next_step,
            filename=filename,
            patient_id=patient_id,
            timestamp=timestamp,
        )
        return [summary]

    rows = []
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        rows.append(
            build_clinical_summary(
                finding_text=finding_text_from_risk(risk_level),
                location_text=region_from_prediction(pred, image_shape),
                confidence_pct=conf_pct,
                attention_label=quality.stability_label,
                attention_score=quality.stability_score,
                risk_level=risk_level,
                review_needed=True if config.workflow.review_on_any_finding or quality.review_needed else False,
                next_step=config.workflow.suggested_next_step,
                filename=filename,
                patient_id=patient_id,
                timestamp=timestamp,
            )
        )
    return rows


def image_level_summary(
    filename: str,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    patient_id: str,
    timestamp: str,
    input_guard: WristInputGuardResult,
) -> dict:
    conf_values = [confidence_to_percent(pred) for pred in predictions]
    max_conf = round(max(conf_values, default=0.0), 2)
    overall_risk = classify_risk(max_conf, config.risk)
    return {
        "patient_id": patient_id,
        "timestamp": timestamp,
        "filename": filename,
        "prediction_present": bool(predictions),
        "overall_risk": overall_risk,
        "overall_risk_label": RISK_STYLES[overall_risk]["label"],
        "max_confidence_percent": max_conf,
        "mean_confidence_percent": round(float(np.mean(conf_values)), 2) if conf_values else 0.0,
        "finding_count": len(predictions),
        "attention_compactness_score": quality.compactness_score,
        "attention_entropy_score": quality.entropy_score,
        "attention_stability_score": quality.stability_score,
        "attention_stability_label": quality.stability_label,
        "input_guard_status": input_guard.status,
        "input_guard_flagged": input_guard.flagged,
        "input_guard_reasons": ",".join(input_guard.reasons),
        "input_dynamic_range": input_guard.dynamic_range,
        "input_colorfulness": input_guard.colorfulness,
        "input_mean_saturation": input_guard.mean_saturation,
        "input_high_saturation_ratio": input_guard.high_saturation_ratio,
        "input_aspect_ratio": input_guard.aspect_ratio,
        "review_needed": True,
    }


def load_ground_truth(path: Optional[str]) -> Optional[pd.DataFrame]:
    if not path or not os.path.exists(path):
        return None
    if path.lower().endswith(".csv"):
        return pd.read_csv(path)
    return pd.read_excel(path)


def binary_auc(y_true: np.ndarray, y_score: np.ndarray) -> tuple[Optional[float], Optional[float]]:
    """Calculate tie-safe ROC/PR areas; undefined metrics are returned as None."""
    if len(y_true) == 0 or len(y_true) != len(y_score):
        return None, None
    order = np.argsort(-y_score, kind="stable")
    y_true = y_true[order]
    y_score = y_score[order]
    positives = int(y_true.sum())
    negatives = int(len(y_true) - positives)
    distinct_ends = np.r_[np.where(np.diff(y_score))[0], len(y_score) - 1]
    tps = np.cumsum(y_true)[distinct_ends]
    fps = (distinct_ends + 1) - tps

    roc_auc: Optional[float] = None
    if positives and negatives:
        tpr = np.r_[0.0, tps / positives]
        fpr = np.r_[0.0, fps / negatives]
        roc_auc = float(np.trapezoid(tpr, fpr))

    pr_auc: Optional[float] = None
    if positives:
        recalls = np.r_[0.0, tps / positives]
        precisions = np.r_[1.0, tps / np.maximum(tps + fps, 1)]
        pr_auc = float(np.trapezoid(precisions, recalls))
    return roc_auc, pr_auc


def compute_metrics(image_summary_df: pd.DataFrame, ground_truth_df: Optional[pd.DataFrame]) -> Optional[dict]:
    if ground_truth_df is None or ground_truth_df.empty:
        return None
    if image_summary_df.empty or "filename" not in image_summary_df.columns:
        return None
    if "processing_status" in image_summary_df.columns:
        image_summary_df = image_summary_df.loc[image_summary_df["processing_status"] == "OK"].copy()
        if image_summary_df.empty:
            return None
    required_cols = {"filename", "Has Fracture GT"}
    gt = ground_truth_df.rename(columns={"Filename": "filename"})
    if not required_cols.issubset(set(gt.columns)):
        raise ValueError("Ground truth file must contain columns: Filename, Has Fracture GT")

    merged = image_summary_df.merge(gt[list(required_cols)], on="filename", how="inner")
    if merged.empty:
        return None

    y_true = merged["Has Fracture GT"].astype(int).to_numpy()
    y_pred = merged["prediction_present"].astype(int).to_numpy()
    y_score = (merged["max_confidence_percent"].astype(float).to_numpy() / 100.0)

    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())

    recall = tp / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
    false_negative_rate = fn / (fn + tp) if (fn + tp) else 0.0
    f1_score = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    roc_auc, pr_auc = binary_auc(y_true, y_score)

    return {
        "evaluated_images": int(len(merged)),
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "recall": round(recall, 4),
        "specificity": round(specificity, 4),
        "precision": round(precision, 4),
        "false_positive_rate": round(false_positive_rate, 4),
        "false_negative_rate": round(false_negative_rate, 4),
        "f1_score": round(f1_score, 4),
        "roc_auc": round(roc_auc, 4) if roc_auc is not None else None,
        "pr_auc": round(pr_auc, 4) if pr_auc is not None else None,
    }


def style_excel_report(writer: pd.ExcelWriter) -> None:
    """Apply a compact, readable review style without changing report values."""
    from openpyxl.styles import Alignment, Font, PatternFill

    header_fill = PatternFill("solid", fgColor="1F2937")
    header_font = Font(color="FFFFFF", bold=True)
    for worksheet in writer.book.worksheets:
        worksheet.freeze_panes = "A2"
        worksheet.sheet_view.showGridLines = False
        worksheet.auto_filter.ref = worksheet.dimensions
        worksheet.row_dimensions[1].height = 28
        for cell in worksheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for column_cells in worksheet.iter_cols():
            values = ["" if cell.value is None else str(cell.value) for cell in column_cells[:250]]
            longest = max((len(value) for value in values), default=0)
            width = min(max(longest + 2, 11), 48)
            worksheet.column_dimensions[column_cells[0].column_letter].width = width
            for cell in column_cells[1:]:
                cell.alignment = Alignment(vertical="top", wrap_text=width >= 32)


# ============================================================
# Main pipeline
# ============================================================


def run_pipeline(config: PipelineConfig) -> int:
    optimize_cpu_runtime()
    session = build_scan_session(config.output_folder, config.workflow.patient_id, config.workflow.enable_scan_history)
    comparison_dir = Path(session["session_root"]) / "review_panels"
    comparison_dir.mkdir(parents=True, exist_ok=True)
    visual_dirs = {
        "visual_review": Path(session["session_root"]) / "00_visual_review",
        "originals": Path(session["session_root"]) / "01_originals",
        "detections": Path(session["session_root"]) / "02_ai_findings",
        "non_gradcam": Path(session["session_root"]) / "03_non_gradcam",
        "gradcam": Path(session["session_root"]) / "04_gradcam",
    }
    for directory in visual_dirs.values():
        directory.mkdir(parents=True, exist_ok=True)
    log, log_file = make_logger(session["log_dir"])

    registered_path = _model_registry.model_path(_ACTIVE_ROLE).resolve()
    configured_path = Path(config.model_path).resolve()
    model_name = _model_registry.active_model_name(_ACTIVE_ROLE) if configured_path == registered_path else "CLI_OVERRIDE"
    run_manifest = {
        "schema_version": 1,
        "patient_id": session["patient_id"],
        "timestamp": session["timestamp"],
        "model_role": _ACTIVE_ROLE,
        "model_name": model_name,
        "model_path": str(configured_path),
        "model_sha256": sha256_file(str(configured_path)),
        "model_backend": resolve_model_backend_label(str(configured_path)),
        "visual_review_layout": "2x2 original | detection | non-gradcam | detector-gradcam",
        "config": asdict(config),
        "safety_scope": "AI-assisted wrist fracture finding; human clinical review required",
    }
    write_json(Path(session["session_root"]) / "run_manifest.json", run_manifest)

    log("=== SETUP ===")
    log("Starting Wrist Assistant Upgraded")
    log(f"Python: {sys.executable}")
    log(f"NumPy: {np.__version__}")
    log(f"OpenCV: {cv2.__version__}")
    log(f"Log file: {log_file}")
    log("Explainability requested: dual non-GradCAM + detector Grad-CAM")
    log(f"Model path: {config.model_path}")
    log(f"Model identity: {model_name} | sha256={run_manifest['model_sha256'][:16]}...")
    log(f"Input folder: {config.input_folder}")
    log(f"Session output: {session['session_root']}")
    log(f"CPU mode: {config.performance.cpu_mode}")

    try:
        model = YOLO(config.model_path)
    except Exception as exc:
        log(f"[ERROR] Model loading failed: {exc}")
        return 2

    if config.performance.export_onnx_on_demand:
        onnx_target = config.performance.onnx_path or str(Path(config.model_path).with_suffix(".onnx"))
        export_yolo_to_onnx(YOLO, config.model_path, onnx_target, config.imgsz, log, quantize=config.performance.quantize_onnx)

    files = image_files(config.input_folder)
    if not files:
        log(f"[WARN] No images found. Put wrist X-rays in: {config.input_folder}")
        return 3

    detail_rows: list[dict] = []
    image_rows: list[dict] = []
    stability_predictor = make_stability_predictor(model, config)

    for index, filename in enumerate(files, start=1):
        log(f"=== IMAGE {index}/{len(files)} : {filename} ===")
        image_path = os.path.join(config.input_folder, filename)
        image = cv2.imread(image_path)
        if image is None:
            log(f"[WARN] Unreadable image skipped: {filename}")
            image_rows.append({
                "patient_id": session["patient_id"],
                "timestamp": session["timestamp"],
                "filename": filename,
                "processing_status": "ERROR_UNREADABLE_IMAGE",
                "prediction_present": False,
                "review_needed": True,
            })
            continue

        try:
            input_guard = analyze_wrist_input(image, config.input_guard)
            log(
                f"[INPUT_GUARD] status={input_guard.status} | reasons={','.join(input_guard.reasons) or 'none'} | "
                f"dynamic_range={input_guard.dynamic_range} | colorfulness={input_guard.colorfulness}"
            )
            predictions, _meta = run_local_inference(model, image, config, log)
            predictions = postprocess_predictions(predictions, config.postprocess, log)
            predictions = calibrate_predictions(predictions, config.calibration, log)
            non_gradcam_heatmap = build_compact_heatmap(image.shape, predictions, config.heatmap)
            if predictions:
                quality = evaluate_heatmap_quality(image, non_gradcam_heatmap, stability_predictor, config.heatmap)
            else:
                quality = HeatmapQuality(
                    compactness_score=0.0,
                    entropy_score=0.0,
                    stability_score=1.0,
                    stability_label="NO_MODEL_ATTENTION",
                    review_needed=False,
                )
            if predictions:
                gradcam_result = build_explainability_heatmap(
                    "gradcam",
                    lambda: non_gradcam_heatmap,
                    model=model,
                    image=image,
                    predictions=predictions,
                    heatmap_config=config.heatmap,
                    performance_config=config.performance,
                    model_backend=resolve_model_backend_label(config.model_path),
                    inference_imgsz=config.imgsz,
                )
                gradcam_heatmap = gradcam_result.heatmap if gradcam_result.mode_used == "gradcam" else np.zeros_like(non_gradcam_heatmap)
                gradcam_used = gradcam_result.mode_used
                gradcam_warning = gradcam_result.warning
            else:
                gradcam_heatmap = np.zeros_like(non_gradcam_heatmap)
                gradcam_used = "not_run_no_retained_finding"
                gradcam_warning = None
            gradcam_concentration = compute_detection_attention_concentration(gradcam_heatmap, predictions)
            if not predictions:
                gradcam_qc_status = "NOT_APPLICABLE_NO_FINDING"
            elif gradcam_used == "gradcam" and gradcam_concentration >= 0.70:
                gradcam_qc_status = "PASS"
            else:
                gradcam_qc_status = "REVIEW"
            if gradcam_warning:
                log(f"[WARN] {gradcam_warning}")
            annotated, non_gradcam_overlay, raw_heatmap = annotate_image(
                image, predictions, config, quality, non_gradcam_heatmap, input_guard,
            )
            gradcam_overlay, gradcam_label = build_gradcam_review_overlay(
                image,
                gradcam_heatmap,
                gradcam_used,
                gradcam_warning,
                config.heatmap.overlay_alpha,
            )
            review_panel = build_review_panel(
                image,
                annotated,
                non_gradcam_overlay,
                gradcam_overlay=gradcam_overlay,
                gradcam_label=gradcam_label,
                predictions=predictions,
                config=config,
                quality=quality,
                input_guard=input_guard,
            )

            out_image = os.path.join(session["session_root"], filename)
            out_heatmap = os.path.join(session["heatmap_dir"], filename)
            out_raw_heatmap = os.path.join(session["raw_heatmap_dir"], filename)
            cv2.imwrite(out_image, annotated)
            cv2.imwrite(out_heatmap, non_gradcam_overlay)
            cv2.imwrite(str(visual_dirs["originals"] / filename), image)
            cv2.imwrite(str(visual_dirs["detections"] / filename), annotated)
            cv2.imwrite(str(visual_dirs["non_gradcam"] / filename), non_gradcam_overlay)
            cv2.imwrite(str(visual_dirs["gradcam"] / filename), gradcam_overlay)
            cv2.imwrite(str(visual_dirs["visual_review"] / filename), review_panel)
            if config.performance.save_raw_heatmap:
                cv2.imwrite(out_raw_heatmap, raw_heatmap)
            cv2.imwrite(str(comparison_dir / filename), review_panel)

            new_detail_rows = prediction_rows(
                    filename=filename,
                    predictions=predictions,
                    config=config,
                    quality=quality,
                    patient_id=session["patient_id"],
                    timestamp=session["timestamp"],
                    image_shape=image.shape,
                )
            for row in new_detail_rows:
                row["input_guard_status"] = input_guard.status
                row["input_guard_reasons"] = ",".join(input_guard.reasons)
                row["model_name"] = model_name
            detail_rows.extend(new_detail_rows)
            summary = image_level_summary(filename, predictions, config, quality, session["patient_id"], session["timestamp"], input_guard)
            summary["processing_status"] = "OK"
            summary["model_name"] = model_name
            summary["model_sha256"] = run_manifest["model_sha256"]
            summary["explainability_requested"] = "dual_non_gradcam_and_detector_gradcam"
            summary["explainability_used"] = f"non_gradcam+{gradcam_used}"
            summary["explainability_warning"] = gradcam_warning or ""
            summary["gradcam_attention_concentration"] = round(gradcam_concentration, 4)
            summary["gradcam_visual_qc_status"] = gradcam_qc_status
            summary["gradcam_target_layer"] = config.heatmap.gradcam_target_layer
            image_rows.append(summary)
            write_json(Path(session["summary_dir"]) / f"{Path(filename).stem}.json", summary)

            log(
                f"[INFO] findings={len(predictions)} | max_conf={summary['max_confidence_percent']}% | "
                f"stability={summary['attention_stability_label']} ({summary['attention_stability_score']}) | "
                f"explainability=non_gradcam+{gradcam_used} | "
                f"gradcam_qc={gradcam_qc_status} ({gradcam_concentration:.3f})"
            )
        except Exception as exc:
            log(f"[ERROR] Failed on {filename}: {exc}")
            image_rows.append({
                "patient_id": session["patient_id"],
                "timestamp": session["timestamp"],
                "filename": filename,
                "processing_status": "ERROR_PROCESSING",
                "processing_error": str(exc),
                "prediction_present": False,
                "review_needed": True,
                "model_name": model_name,
            })

    detail_df = pd.DataFrame(detail_rows)
    image_df = pd.DataFrame(image_rows)
    ground_truth_df = load_ground_truth(config.ground_truth_file)
    metrics = compute_metrics(image_df, ground_truth_df)

    report_path = Path(session["session_root"]) / "Wrist_Fracture_Local_Report_Upgraded.xlsx"
    metrics_path = Path(session["session_root"]) / "Wrist_Fracture_Local_Metrics_Upgraded.json"
    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        image_df.to_excel(writer, sheet_name="Image Summary", index=False)
        detail_df.to_excel(writer, sheet_name="Clinical Findings", index=False)
        pd.DataFrame([{"setting": key, "value": value} for key, value in asdict(config).items() if key not in {"risk", "postprocess", "calibration", "heatmap", "performance", "workflow"}]).to_excel(
            writer, sheet_name="Config", index=False
        )
        pd.DataFrame([asdict(config.risk)]).to_excel(writer, sheet_name="RiskConfig", index=False)
        pd.DataFrame([asdict(config.postprocess)]).to_excel(writer, sheet_name="PostprocessConfig", index=False)
        pd.DataFrame([asdict(config.calibration)]).to_excel(writer, sheet_name="CalibrationConfig", index=False)
        pd.DataFrame([asdict(config.heatmap)]).to_excel(writer, sheet_name="HeatmapConfig", index=False)
        pd.DataFrame([asdict(config.performance)]).to_excel(writer, sheet_name="PerformanceConfig", index=False)
        pd.DataFrame([asdict(config.workflow)]).to_excel(writer, sheet_name="WorkflowConfig", index=False)
        pd.DataFrame([asdict(config.input_guard)]).to_excel(writer, sheet_name="InputGuardConfig", index=False)
        pd.DataFrame([{key: value for key, value in run_manifest.items() if key != "config"}]).to_excel(writer, sheet_name="RunManifest", index=False)
        if metrics:
            pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)
        style_excel_report(writer)

    if metrics:
        write_json(metrics_path, metrics)

    log("=== REPORT ===")
    log("Explainability mode requested: dual non-GradCAM + detector Grad-CAM")
    log(f"Saved report: {report_path}")
    log(f"Annotated images: {session['session_root']}")
    log(f"Heatmaps: {session['heatmap_dir']}")
    log(f"Review panels: {comparison_dir}")
    log(f"Quick visual review: {visual_dirs['visual_review']}")
    if config.performance.save_raw_heatmap:
        log(f"Raw heatmaps: {session['raw_heatmap_dir']}")
    if metrics:
        log(f"Metrics JSON: {metrics_path}")
    log("Finished Wrist Assistant Upgraded")
    if image_rows and not any(row.get("processing_status") == "OK" for row in image_rows):
        log("[ERROR] Every input image failed processing; report retained for audit.")
        return 4
    return 0


# ============================================================
# CLI
# ============================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local wrist fracture AI-assisted inference.")
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--model", default=None,
                        help="Override model path. Omit to use MODEL_REGISTRY.json (recommended).")
    parser.add_argument("--conf", type=float, default=None)
    parser.add_argument("--iou", type=float, default=None)
    parser.add_argument("--imgsz", type=int, default=None)
    parser.add_argument("--device", default=None)
    parser.add_argument("--ground-truth", default=None)
    parser.add_argument("--config", default=str(WRIST_ROOT / "wrist_local_assistant_config.json"))
    parser.add_argument("--patient", default=None, help="Patient ID for scan session. Overrides config.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_runtime_config(PipelineConfig(config_file=args.config))
    overrides: dict = {}
    if args.input is not None:
        overrides["input_folder"] = args.input
    if args.output is not None:
        output = Path(args.output)
        overrides.update(
            output_folder=str(output),
            output_file=str(output / "Wrist_Fracture_Local_Report_Upgraded.xlsx"),
            metrics_file=str(output / "Wrist_Fracture_Local_Metrics_Upgraded.json"),
        )
    if args.model is not None:
        overrides["model_path"] = args.model
    if args.ground_truth is not None:
        overrides["ground_truth_file"] = args.ground_truth
    for key in ("conf", "iou", "imgsz", "device"):
        value = getattr(args, key)
        if value is not None:
            overrides[key] = value
    if overrides:
        config = PipelineConfig(**{**config.__dict__, **overrides})
    if args.patient is not None:
        config = PipelineConfig(**{**config.__dict__, "workflow": WorkflowConfig(
            patient_id=args.patient,
            enable_scan_history=config.workflow.enable_scan_history,
            review_on_any_finding=config.workflow.review_on_any_finding,
            review_on_unstable_attention=config.workflow.review_on_unstable_attention,
            suggested_next_step=config.workflow.suggested_next_step,
        )})
    # An explicit device always wins over performance.cpu_mode from JSON.
    if args.device is not None:
        config = PipelineConfig(**{**config.__dict__,
            "device": args.device,
            "performance": PerformanceConfig(**{
                **config.performance.__dict__,
                "cpu_mode": args.device.lower() in ("cpu", ""),
            }),
        })
    raise SystemExit(run_pipeline(config))


if __name__ == "__main__":
    main()
