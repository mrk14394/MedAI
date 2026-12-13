"""Brain tumor local assistant, upgraded for clinical readability and CPU-friendly deployment."""

from __future__ import annotations

import argparse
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
TUMOR_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = TUMOR_ROOT.parent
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
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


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
    except OSError:
        # Keep runtime resilient on locked or compressed Windows folders.
        pass


add_optional_dependency_path(PYDEPS)

import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO

add_optional_dependency_path(PYDEPS_CUDA)

from medai_extensions.gradcam_tools import build_explainability_heatmap
from medai_extensions.heatmap_tools import (
    HeatmapConfig,
    HeatmapQuality,
    build_compact_heatmap,
    evaluate_heatmap_quality,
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
    model_path: str = str(SHARED_ROOT / "runs/detect/tumor_yolo11s_img640/weights/best.pt")
    input_folder: str = str(TUMOR_ROOT / "inputs/brain_images")
    output_folder: str = str(TUMOR_ROOT / "outputs/tumor_results_upgraded")
    output_file: str = str(TUMOR_ROOT / "outputs/tumor_results_upgraded/Brain_Tumor_Local_Report_Upgraded.xlsx")
    metrics_file: str = str(TUMOR_ROOT / "outputs/tumor_results_upgraded/Brain_Tumor_Local_Metrics_Upgraded.json")
    config_file: str = str(TUMOR_ROOT / "tumor_local_assistant_config.json")
    ground_truth_file: Optional[str] = None
    conf: float = 0.10
    iou: float = 0.70
    imgsz: int = 640
    device: str = "cpu"
    risk: RiskConfig = RiskConfig()
    postprocess: PostprocessConfig = PostprocessConfig()
    calibration: CalibrationConfig = CalibrationConfig()
    heatmap: HeatmapConfig = HeatmapConfig()
    performance: PerformanceConfig = PerformanceConfig(max_dimension=896)
    workflow: WorkflowConfig = WorkflowConfig(patient_id="BRAIN-DEMO")


RISK_STYLES = {
    "HIGH": {"label": "High-risk AI-assisted finding", "color": (0, 0, 255)},
    "MEDIUM": {"label": "Moderate-risk suggested finding", "color": (0, 165, 255)},
    "LOW": {"label": "Low-risk review-needed finding", "color": (0, 255, 255)},
    "NONE": {"label": "No AI-assisted finding; clinical review still required", "color": (0, 255, 0)},
}


def make_logger(log_dir: str):
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    log_file = log_path / f"tumor_assistant_upgraded_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    def log(message: str) -> None:
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        print(line)
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    return log, str(log_file)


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

    merged = asdict(base)
    merged.update({k: v for k, v in raw.items() if k not in {"risk", "postprocess", "calibration", "heatmap", "performance", "workflow"}})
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
    return PipelineConfig(**merged)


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
    return f"{vertical}-{horizontal} intracranial region"


def finding_text_from_risk(risk_level: str) -> str:
    if risk_level == "HIGH":
        return "Possible brain tumor finding"
    if risk_level == "MEDIUM":
        return "Suspicious intracranial lesion finding"
    if risk_level == "LOW":
        return "Low-confidence brain lesion finding"
    return "No AI-assisted lesion finding"


def annotate_image(
    image: np.ndarray,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    heatmap: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    annotated = image.copy()
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        if risk_level == "NONE":
            continue
        x1, y1, x2, y2 = box_from_prediction(pred, annotated.shape)
        style = RISK_STYLES[risk_level]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), style["color"], 2)
        draw_text_shadow(annotated, f"{style['label']} | {conf_pct:.2f}%", (x1, max(20, y1 - 6)), scale=0.46)

    overall_risk = classify_risk(max((confidence_to_percent(pred) for pred in predictions), default=0.0), config.risk)
    raw_heatmap = render_raw_heatmap(heatmap, config.heatmap)
    heatmap_overlay = render_heatmap_overlay(annotated, heatmap, config.heatmap)

    place_text_top_left(annotated, f"Overall: {RISK_STYLES[overall_risk]['label']}", 0)
    place_text_top_left(annotated, f"Confidence: {max((confidence_to_percent(pred) for pred in predictions), default=0.0):.2f}%", 1)
    place_text_top_left(annotated, f"Attention Stability: {quality.stability_label} ({quality.stability_score:.2f})", 2)
    place_text_top_left(annotated, "AI-assisted finding only; clinician review required", 3, scale=0.44)
    if quality.review_needed:
        draw_text_shadow(annotated, "ATTENTION UNSTABLE", (16, 24 + 4 * 18), scale=0.52)
    place_text_top_left(heatmap_overlay, f"Explainability: {config.heatmap.explainability_mode}", 4)
    return annotated, heatmap_overlay, raw_heatmap


def build_predictions_from_result(result, meta: dict) -> list[dict]:
    predictions: list[dict] = []
    if result.boxes is None:
        return predictions

    scale_x = float(meta.get("scale_x", 1.0))
    scale_y = float(meta.get("scale_y", 1.0))
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].detach().cpu().numpy().tolist()
        conf = float(box.conf[0].detach().cpu().item())
        cls_id = int(box.cls[0].detach().cpu().item()) if box.cls is not None else 0
        predictions.append(
            {
                "x": ((x1 + x2) / 2.0) * scale_x,
                "y": ((y1 + y2) / 2.0) * scale_y,
                "width": (x2 - x1) * scale_x,
                "height": (y2 - y1) * scale_y,
                "confidence": conf,
                "class": cls_id,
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
        predictions, _ = run_model_predict(model, image_variant, config, "cpu" if config.performance.cpu_mode else config.device)
        predictions = postprocess_predictions(predictions, config.postprocess, lambda _message: None)
        predictions = calibrate_predictions(predictions, config.calibration, lambda _message: None)
        return predictions

    return predictor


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
        return [
            build_clinical_summary(
                finding_text="No AI-assisted lesion finding",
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
        ]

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
        "review_needed": True if quality.review_needed or predictions else True,
    }


def load_ground_truth(path: Optional[str]) -> Optional[pd.DataFrame]:
    if not path or not os.path.exists(path):
        return None
    if path.lower().endswith(".csv"):
        return pd.read_csv(path)
    return pd.read_excel(path)


def binary_auc(y_true: np.ndarray, y_score: np.ndarray) -> tuple[float, float]:
    order = np.argsort(-y_score)
    y_true = y_true[order]
    y_score = y_score[order]

    positives = max(int(y_true.sum()), 1)
    negatives = max(int((1 - y_true).sum()), 1)
    tps = np.cumsum(y_true)
    fps = np.cumsum(1 - y_true)
    recalls = tps / positives
    precisions = tps / np.maximum(tps + fps, 1)
    fprs = fps / negatives

    roc_auc = float(np.trapz(recalls, fprs))
    pr_auc = float(np.trapz(precisions, recalls))
    return max(0.0, min(roc_auc, 1.0)), max(0.0, min(pr_auc, 1.0))


def compute_metrics(image_summary_df: pd.DataFrame, ground_truth_df: Optional[pd.DataFrame]) -> Optional[dict]:
    if ground_truth_df is None or ground_truth_df.empty:
        return None
    required_cols = {"filename", "Has Tumor GT"}
    gt = ground_truth_df.rename(columns={"Filename": "filename"})
    if not required_cols.issubset(set(gt.columns)):
        raise ValueError("Ground truth file must contain columns: Filename, Has Tumor GT")
    merged = image_summary_df.merge(gt[list(required_cols)], on="filename", how="inner")
    if merged.empty:
        return None

    y_true = merged["Has Tumor GT"].astype(int).to_numpy()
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
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
    }


def run_pipeline(config: PipelineConfig) -> None:
    optimize_cpu_runtime()
    session = build_scan_session(config.output_folder, config.workflow.patient_id, config.workflow.enable_scan_history)
    log, log_file = make_logger(session["log_dir"])

    log("=== SETUP ===")
    log("Starting Tumor Assistant Upgraded")
    log(f"Python: {sys.executable}")
    log(f"NumPy: {np.__version__}")
    log(f"OpenCV: {cv2.__version__}")
    log(f"Log file: {log_file}")
    log(f"Explainability requested: {config.heatmap.explainability_mode}")
    log(f"Model path: {config.model_path}")
    log(f"Input folder: {config.input_folder}")
    log(f"Session output: {session['session_root']}")
    log(f"CPU mode: {config.performance.cpu_mode}")

    try:
        model = YOLO(config.model_path)
    except Exception as exc:
        log(f"[ERROR] Model loading failed: {exc}")
        return

    if config.performance.export_onnx_on_demand:
        onnx_target = config.performance.onnx_path or str(Path(config.model_path).with_suffix(".onnx"))
        export_yolo_to_onnx(YOLO, config.model_path, onnx_target, config.imgsz, log, quantize=config.performance.quantize_onnx)

    files = image_files(config.input_folder)
    if not files:
        log(f"[WARN] No images found. Put brain MRI/CT images in: {config.input_folder}")
        return

    detail_rows: list[dict] = []
    image_rows: list[dict] = []
    stability_predictor = make_stability_predictor(model, config)

    for index, filename in enumerate(files, start=1):
        log(f"=== IMAGE {index}/{len(files)} : {filename} ===")
        image_path = os.path.join(config.input_folder, filename)
        image = cv2.imread(image_path)
        if image is None:
            log(f"[WARN] Unreadable image skipped: {filename}")
            continue

        try:
            predictions, _meta = run_local_inference(model, image, config, log)
            predictions = postprocess_predictions(predictions, config.postprocess, log)
            predictions = calibrate_predictions(predictions, config.calibration, log)
            explainability = build_explainability_heatmap(
                config.heatmap.explainability_mode,
                lambda: build_compact_heatmap(image.shape, predictions, config.heatmap),
                model=model,
                image=image,
                predictions=predictions,
                heatmap_config=config.heatmap,
                performance_config=config.performance,
                model_backend=resolve_model_backend_label(config.model_path),
                inference_imgsz=config.imgsz,
            )
            heatmap = explainability.heatmap
            explainability_used = explainability.mode_used
            if explainability.warning:
                log(f"[WARN] {explainability.warning}")
            quality = evaluate_heatmap_quality(image, heatmap, stability_predictor, config.heatmap)
            annotated, heatmap_overlay, raw_heatmap = annotate_image(image, predictions, config, quality, heatmap)

            out_image = os.path.join(session["session_root"], filename)
            out_heatmap = os.path.join(session["heatmap_dir"], filename)
            out_raw_heatmap = os.path.join(session["raw_heatmap_dir"], filename)
            cv2.imwrite(out_image, annotated)
            cv2.imwrite(out_heatmap, heatmap_overlay)
            if config.performance.save_raw_heatmap:
                cv2.imwrite(out_raw_heatmap, raw_heatmap)

            detail_rows.extend(
                prediction_rows(
                    filename=filename,
                    predictions=predictions,
                    config=config,
                    quality=quality,
                    patient_id=session["patient_id"],
                    timestamp=session["timestamp"],
                    image_shape=image.shape,
                )
            )
            summary = image_level_summary(filename, predictions, config, quality, session["patient_id"], session["timestamp"])
            summary["explainability_requested"] = config.heatmap.explainability_mode
            summary["explainability_used"] = explainability_used
            summary["explainability_warning"] = explainability.warning or ""
            image_rows.append(summary)
            write_json(Path(session["summary_dir"]) / f"{Path(filename).stem}.json", summary)

            log(
                f"[INFO] findings={len(predictions)} | max_conf={summary['max_confidence_percent']}% | "
                f"stability={summary['attention_stability_label']} ({summary['attention_stability_score']}) | "
                f"explainability={config.heatmap.explainability_mode}->{explainability_used}"
            )
        except Exception as exc:
            log(f"[ERROR] Failed on {filename}: {exc}")

    detail_df = pd.DataFrame(detail_rows)
    image_df = pd.DataFrame(image_rows)
    ground_truth_df = load_ground_truth(config.ground_truth_file)
    metrics = compute_metrics(image_df, ground_truth_df)

    report_path = Path(session["session_root"]) / "Brain_Tumor_Local_Report_Upgraded.xlsx"
    metrics_path = Path(session["session_root"]) / "Brain_Tumor_Local_Metrics_Upgraded.json"
    with pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="Clinical Findings", index=False)
        image_df.to_excel(writer, sheet_name="Image Summary", index=False)
        pd.DataFrame([{"setting": key, "value": value} for key, value in asdict(config).items() if key not in {"risk", "postprocess", "calibration", "heatmap", "performance", "workflow"}]).to_excel(
            writer, sheet_name="Config", index=False
        )
        pd.DataFrame([asdict(config.risk)]).to_excel(writer, sheet_name="RiskConfig", index=False)
        pd.DataFrame([asdict(config.postprocess)]).to_excel(writer, sheet_name="PostprocessConfig", index=False)
        pd.DataFrame([asdict(config.calibration)]).to_excel(writer, sheet_name="CalibrationConfig", index=False)
        pd.DataFrame([asdict(config.heatmap)]).to_excel(writer, sheet_name="HeatmapConfig", index=False)
        pd.DataFrame([asdict(config.performance)]).to_excel(writer, sheet_name="PerformanceConfig", index=False)
        pd.DataFrame([asdict(config.workflow)]).to_excel(writer, sheet_name="WorkflowConfig", index=False)
        if metrics:
            pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)

    if metrics:
        write_json(metrics_path, metrics)

    log("=== REPORT ===")
    log(f"Explainability mode requested: {config.heatmap.explainability_mode}")
    log(f"Saved report: {report_path}")
    log(f"Annotated images: {session['session_root']}")
    log(f"Heatmaps: {session['heatmap_dir']}")
    if config.performance.save_raw_heatmap:
        log(f"Raw heatmaps: {session['raw_heatmap_dir']}")
    if metrics:
        log(f"Metrics JSON: {metrics_path}")
    log("Finished Tumor Assistant Upgraded")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local brain tumor AI-assisted inference.")
    parser.add_argument("--input", default=str(TUMOR_ROOT / "inputs/brain_images"))
    parser.add_argument("--output", default=str(TUMOR_ROOT / "outputs/tumor_results_upgraded"))
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/tumor_yolo11s_img640/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ground-truth", default=None)
    parser.add_argument("--config", default=str(TUMOR_ROOT / "tumor_local_assistant_config.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output = Path(args.output)
    base_config = PipelineConfig(
        model_path=args.model,
        input_folder=args.input,
        output_folder=str(output),
        output_file=str(output / "Brain_Tumor_Local_Report_Upgraded.xlsx"),
        metrics_file=str(output / "Brain_Tumor_Local_Metrics_Upgraded.json"),
        ground_truth_file=args.ground_truth,
        conf=args.conf,
        iou=args.iou,
        imgsz=args.imgsz,
        device=args.device,
        config_file=args.config,
    )
    config = load_runtime_config(base_config)
    run_pipeline(config)


if __name__ == "__main__":
    main()
