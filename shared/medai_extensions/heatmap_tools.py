"""Custom heatmap helpers for MedAI.

Purpose:
- Preserve the current non-GradCAM philosophy.
- Improve stability and readability of box-derived heatmaps.
- Provide simple quality scores that clinicians can inspect.
- Offer an optional clinical segmented renderer for clearer review.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import cv2
import numpy as np

from medai_extensions.gradcam_tools import build_explainability_heatmap, resolve_explainability_mode


@dataclass(frozen=True)
class HeatmapConfig:
    enabled: bool = True
    lower_percentile: float = 5.0
    upper_percentile: float = 99.0
    edge_margin_ratio: float = 0.05
    gaussian_divisor: float = 7.0
    overlay_alpha: float = 0.35
    stability_check_enabled: bool = True
    stability_rotation_deg: float = 4.0
    stability_brightness_shift: float = 0.08
    stability_translation_ratio: float = 0.03
    stability_threshold: float = 0.55
    explainability_mode: str = "non_gradcam"
    render_mode: str = "classic_overlay"
    quantize_levels: int = 6
    min_visible_intensity: float = 0.12
    background_dimming: float = 0.45
    contour_threshold: float = 0.66
    contour_thickness: int = 2
    color_map: str = "turbo"
    max_sigma_fraction: float = 0.08
    gradcam_target_layer: int = -2


@dataclass(frozen=True)
class HeatmapQuality:
    compactness_score: float
    entropy_score: float
    stability_score: float
    stability_label: str
    review_needed: bool


def build_compact_heatmap(
    image_shape: tuple[int, int, int],
    predictions: list[dict],
    config: HeatmapConfig,
) -> np.ndarray:
    """Build a cleaner box-derived heatmap with mild edge suppression."""
    heat = np.zeros(image_shape[:2], dtype=np.float32)
    height, width = image_shape[:2]

    edge_mask = _edge_suppression_mask(height, width, config.edge_margin_ratio)

    for pred in predictions:
        conf = float(pred.get("confidence", 0.0))
        if conf <= 0:
            continue
        x1, y1, x2, y2 = _box_from_prediction(pred, width, height)
        if x2 <= x1 or y2 <= y1:
            continue

        roi_h = y2 - y1 + 1
        roi_w = x2 - x1 + 1
        max_sigma = max(min(height, width) * max(config.max_sigma_fraction, 0.01), 1.0)
        sigma_x = min(max(roi_w / max(config.gaussian_divisor, 1.0), 1.0), max_sigma)
        sigma_y = min(max(roi_h / max(config.gaussian_divisor, 1.0), 1.0), max_sigma)
        gaussian_x = cv2.getGaussianKernel(roi_w, sigma_x)
        gaussian_y = cv2.getGaussianKernel(roi_h, sigma_y)
        blob = (gaussian_y @ gaussian_x.T).astype(np.float32)
        blob *= conf / max(float(blob.max()), 1e-6)
        heat[y1 : y2 + 1, x1 : x2 + 1] += blob

    heat *= edge_mask
    return normalize_heatmap_percentile(heat, config.lower_percentile, config.upper_percentile)


def normalize_heatmap_percentile(
    heatmap: np.ndarray,
    lower_percentile: float,
    upper_percentile: float,
) -> np.ndarray:
    """Normalize heatmap intensity using robust percentiles."""
    if heatmap.size == 0 or float(heatmap.max()) <= 0:
        return np.zeros_like(heatmap, dtype=np.float32)

    low = float(np.percentile(heatmap, lower_percentile))
    high = float(np.percentile(heatmap, upper_percentile))
    if high <= low:
        high = max(float(heatmap.max()), low + 1e-6)

    normalized = np.clip((heatmap - low) / (high - low), 0.0, 1.0).astype(np.float32)
    return normalized


def render_heatmap_overlay(image: np.ndarray, heatmap: np.ndarray, config_or_alpha) -> np.ndarray:
    config = config_or_alpha if isinstance(config_or_alpha, HeatmapConfig) else HeatmapConfig(overlay_alpha=float(config_or_alpha))
    mode = (config.render_mode or "classic_overlay").strip().lower()
    if mode == "clinical_segments":
        return render_clinical_heatmap_overlay(image, heatmap, config)
    return render_classic_heatmap_overlay(image, heatmap, config.overlay_alpha)


def render_classic_heatmap_overlay(image: np.ndarray, heatmap: np.ndarray, alpha: float) -> np.ndarray:
    normalized = np.clip(heatmap, 0.0, 1.0)
    heat_uint8 = np.uint8(normalized * 255.0)
    colored = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)

    # JET renders zero-valued pixels blue. Blend only meaningful attention so
    # the rest of the MRI remains diagnostically readable.
    visible = normalized >= 0.12
    if not np.any(visible):
        return image.copy()

    local_alpha = np.clip((normalized - 0.12) / 0.88, 0.0, 1.0) * float(alpha)
    overlay = image.astype(np.float32).copy()
    blended = (
        image.astype(np.float32) * (1.0 - local_alpha[..., None])
        + colored.astype(np.float32) * local_alpha[..., None]
    )
    overlay[visible] = blended[visible]
    return np.clip(overlay, 0, 255).astype(np.uint8)


def render_clinical_heatmap_overlay(image: np.ndarray, heatmap: np.ndarray, config: HeatmapConfig) -> np.ndarray:
    quantized = quantize_heatmap(heatmap, config.quantize_levels)
    heat_uint8 = np.uint8(np.clip(quantized, 0.0, 1.0) * 255.0)
    colored = cv2.applyColorMap(heat_uint8, _resolve_color_map(config.color_map))

    overlay = image.copy().astype(np.float32)
    overlay *= np.clip(1.0 - config.background_dimming, 0.15, 1.0)

    visible_mask = quantized >= float(config.min_visible_intensity)
    if np.any(visible_mask):
        blended = cv2.addWeighted(colored.astype(np.float32), config.overlay_alpha, image.astype(np.float32), 1.0 - config.overlay_alpha, 0)
        overlay[visible_mask] = blended[visible_mask]

    contour_mask = np.uint8(quantized >= float(config.contour_threshold)) * 255
    contours, _ = cv2.findContours(contour_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        cv2.drawContours(
            overlay,
            contours,
            contourIdx=-1,
            color=(240, 255, 255),
            thickness=max(int(config.contour_thickness), 1),
            lineType=cv2.LINE_AA,
        )

    return np.clip(overlay, 0, 255).astype(np.uint8)


def render_raw_heatmap(heatmap: np.ndarray, config: HeatmapConfig | None = None) -> np.ndarray:
    config = config or HeatmapConfig()
    mode = (config.render_mode or "classic_overlay").strip().lower()
    if mode == "clinical_segments":
        quantized = quantize_heatmap(heatmap, config.quantize_levels)
        heat_uint8 = np.uint8(np.clip(quantized, 0.0, 1.0) * 255.0)
        return cv2.applyColorMap(heat_uint8, _resolve_color_map(config.color_map))
    heat_uint8 = np.uint8(np.clip(heatmap, 0.0, 1.0) * 255.0)
    return cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)


def quantize_heatmap(heatmap: np.ndarray, levels: int) -> np.ndarray:
    levels = max(int(levels), 2)
    normalized = np.clip(heatmap, 0.0, 1.0)
    stepped = np.floor(normalized * levels) / float(levels)
    stepped[normalized <= 0] = 0.0
    return stepped.astype(np.float32)


def _resolve_color_map(color_map: str) -> int:
    key = (color_map or "turbo").strip().lower()
    if key == "inferno":
        return cv2.COLORMAP_INFERNO
    if key == "plasma":
        return cv2.COLORMAP_PLASMA
    if key == "magma":
        return cv2.COLORMAP_MAGMA
    return cv2.COLORMAP_TURBO


def evaluate_heatmap_quality(
    image: np.ndarray,
    base_heatmap: np.ndarray,
    predictor: Callable[[np.ndarray], list[dict]],
    config: HeatmapConfig,
) -> HeatmapQuality:
    compactness_score = compute_compactness_score(base_heatmap)
    entropy_score = compute_entropy_score(base_heatmap)

    if not config.stability_check_enabled:
        stability_score = 1.0
    else:
        stability_score = compute_attention_stability(image, base_heatmap, predictor, config)

    review_needed = stability_score < config.stability_threshold
    stability_label = "HIGH" if stability_score >= 0.80 else "MEDIUM" if stability_score >= config.stability_threshold else "ATTENTION UNSTABLE"
    return HeatmapQuality(
        compactness_score=round(compactness_score, 4),
        entropy_score=round(entropy_score, 4),
        stability_score=round(stability_score, 4),
        stability_label=stability_label,
        review_needed=review_needed,
    )


def compute_compactness_score(heatmap: np.ndarray) -> float:
    if heatmap.size == 0 or float(heatmap.max()) <= 0:
        return 0.0
    normalized = np.clip(heatmap, 0.0, 1.0)
    weights = normalized / max(float(normalized.sum()), 1e-6)
    ys, xs = np.indices(normalized.shape)
    cx = float((xs * weights).sum())
    cy = float((ys * weights).sum())
    dx = xs - cx
    dy = ys - cy
    spread = float(np.sqrt((weights * (dx * dx + dy * dy)).sum()))
    diagonal = float(np.sqrt(normalized.shape[0] ** 2 + normalized.shape[1] ** 2))
    return float(np.clip(1.0 - (spread / max(diagonal * 0.35, 1e-6)), 0.0, 1.0))


def compute_entropy_score(heatmap: np.ndarray) -> float:
    if heatmap.size == 0 or float(heatmap.max()) <= 0:
        return 0.0
    probabilities = heatmap.astype(np.float32).ravel()
    probabilities = probabilities / max(float(probabilities.sum()), 1e-6)
    probabilities = np.clip(probabilities, 1e-9, 1.0)
    entropy = float(-(probabilities * np.log(probabilities)).sum())
    max_entropy = float(np.log(len(probabilities)))
    return float(np.clip(1.0 - (entropy / max(max_entropy, 1e-6)), 0.0, 1.0))


def compute_attention_stability(
    image: np.ndarray,
    base_heatmap: np.ndarray,
    predictor: Callable[[np.ndarray], list[dict]],
    config: HeatmapConfig,
) -> float:
    variants = [
        _rotate_image(image, config.stability_rotation_deg),
        _shift_brightness(image, config.stability_brightness_shift),
        _translate_image(image, config.stability_translation_ratio),
    ]
    base_center = _hotspot_center(base_heatmap)
    if base_center is None:
        return 0.0

    scores: list[float] = []
    base_h, base_w = base_heatmap.shape[:2]
    diagonal = max(float(np.sqrt(base_h ** 2 + base_w ** 2)), 1e-6)

    for variant in variants:
        variant_predictions = predictor(variant)
        variant_heatmap = build_compact_heatmap(variant.shape, variant_predictions, config)
        variant_center = _hotspot_center(variant_heatmap)
        if variant_center is None:
            scores.append(0.0)
            continue
        center_distance = np.linalg.norm(np.array(base_center) - np.array(variant_center)) / diagonal
        overlap = _binary_overlap(base_heatmap, variant_heatmap)
        scores.append(float(np.clip((1.0 - center_distance) * 0.6 + overlap * 0.4, 0.0, 1.0)))

    return float(np.mean(scores)) if scores else 0.0


def _hotspot_center(heatmap: np.ndarray) -> tuple[float, float] | None:
    if heatmap.size == 0 or float(heatmap.max()) <= 0:
        return None
    mask = heatmap >= max(float(np.percentile(heatmap, 90.0)), 0.2)
    if not np.any(mask):
        return None
    ys, xs = np.where(mask)
    return float(xs.mean()), float(ys.mean())


def _binary_overlap(a: np.ndarray, b: np.ndarray) -> float:
    mask_a = a >= max(float(np.percentile(a, 90.0)), 0.2)
    mask_b = b >= max(float(np.percentile(b, 90.0)), 0.2)
    inter = float(np.logical_and(mask_a, mask_b).sum())
    union = float(np.logical_or(mask_a, mask_b).sum())
    return inter / union if union > 0 else 0.0


def _rotate_image(image: np.ndarray, degrees: float) -> np.ndarray:
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2.0, height / 2.0), degrees, 1.0)
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _shift_brightness(image: np.ndarray, shift_ratio: float) -> np.ndarray:
    shifted = image.astype(np.float32) * (1.0 + shift_ratio)
    return np.clip(shifted, 0, 255).astype(np.uint8)


def _translate_image(image: np.ndarray, shift_ratio: float) -> np.ndarray:
    height, width = image.shape[:2]
    dx = int(round(width * shift_ratio))
    dy = int(round(height * shift_ratio))
    matrix = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _edge_suppression_mask(height: int, width: int, margin_ratio: float) -> np.ndarray:
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)
    yy, xx = np.meshgrid(y, x, indexing="ij")
    distances = np.minimum.reduce([xx, 1.0 - xx, yy, 1.0 - yy])
    safe_margin = max(margin_ratio, 1e-4)
    mask = np.clip(distances / safe_margin, 0.35, 1.0)
    return mask.astype(np.float32)


def _box_from_prediction(pred: dict, width: int, height: int) -> tuple[int, int, int, int]:
    x_center = float(pred.get("x", 0.0))
    y_center = float(pred.get("y", 0.0))
    box_w = float(pred.get("width", 0.0))
    box_h = float(pred.get("height", 0.0))
    x1 = max(0, int(round(x_center - box_w / 2.0)))
    y1 = max(0, int(round(y_center - box_h / 2.0)))
    x2 = min(width - 1, int(round(x_center + box_w / 2.0)))
    y2 = min(height - 1, int(round(y_center + box_h / 2.0)))
    return x1, y1, x2, y2
