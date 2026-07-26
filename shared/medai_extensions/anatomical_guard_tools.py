"""Anatomical ROI guard helpers for MedAI brain workflows.

Purpose:
- Reject detections that fall clearly outside the cranial region.
- Keep logic lightweight and CPU-friendly.
- Prevent obvious lower-face / chin false positives from being reported as brain findings.
- Surface multi-panel suspicion when more than one large cranial component exists.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class AnatomicalGuardConfig:
    enabled: bool = True
    cranial_bottom_ratio: float = 0.82
    minimum_head_area_ratio: float = 0.10
    edge_margin_ratio: float = 0.05
    edge_confidence_threshold: float = 0.55
    single_finding_prior: bool = True
    single_finding_confidence_threshold: float = 0.60


@dataclass(frozen=True)
class AnatomicalGuardResult:
    head_bbox: tuple[int, int, int, int] | None
    kept_count: int
    removed_count: int
    reasons: tuple[str, ...]
    component_count: int = 0
    multi_panel_suspected: bool = False


def filter_intracranial_predictions(image: np.ndarray, predictions: list[dict], config: AnatomicalGuardConfig):
    if not config.enabled or image is None or image.size == 0 or not predictions:
        return predictions, AnatomicalGuardResult(None, len(predictions), 0, tuple())

    components = detect_head_components(image, config.minimum_head_area_ratio)
    if not components:
        return predictions, AnatomicalGuardResult(None, len(predictions), 0, ("head_bbox_not_found",), 0, False)

    head_bbox = max(components, key=lambda box: box[2] * box[3])
    component_count = len(components)
    multi_panel_suspected = component_count > 1
    height, width = image.shape[:2]
    margin_x = width * float(config.edge_margin_ratio)
    margin_y = height * float(config.edge_margin_ratio)

    def inside_any_component(cx: float, cy: float) -> bool:
        for x, y, w, h in components:
            cranial_bottom = y + h * float(config.cranial_bottom_ratio)
            if x <= cx <= x + w and y <= cy <= cranial_bottom:
                return True
        return False

    kept: list[dict] = []
    removed = 0
    reasons: list[str] = []
    for pred in predictions:
        cy = float(pred.get("y", 0.0))
        cx = float(pred.get("x", 0.0))
        conf = float(pred.get("confidence", 0.0))
        bw = float(pred.get("width", 0.0))
        bh = float(pred.get("height", 0.0))
        x1 = cx - bw / 2.0
        y1 = cy - bh / 2.0
        x2 = cx + bw / 2.0
        y2 = cy + bh / 2.0

        if not inside_any_component(cx, cy):
            removed += 1
            reasons.append("outside_cranial_roi")
            continue

        touches_edge = x1 <= margin_x or y1 <= margin_y or x2 >= width - margin_x or y2 >= height - margin_y
        if touches_edge and conf < float(config.edge_confidence_threshold):
            removed += 1
            reasons.append("edge_box_low_confidence")
            continue

        kept.append(pred)

    if multi_panel_suspected and config.single_finding_prior and len(kept) > 1:
        kept = sorted(kept, key=lambda pred: float(pred.get("confidence", 0.0)), reverse=True)
        top_conf = float(kept[0].get("confidence", 0.0))
        if top_conf < float(config.single_finding_confidence_threshold) or len(kept) > 2:
            removed += max(0, len(kept) - 1)
            kept = kept[:1]
            reasons.append("multi_panel_top1_only")

    unique_reasons = tuple(sorted(set(reasons)))
    return kept, AnatomicalGuardResult(head_bbox, len(kept), removed, unique_reasons, component_count, multi_panel_suspected)


def detect_head_components(image: np.ndarray, minimum_head_area_ratio: float = 0.10) -> list[tuple[int, int, int, int]]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    if np.mean(thresh) > 127:
        thresh = cv2.bitwise_not(thresh)

    kernel = np.ones((5, 5), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel, iterations=2)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []

    image_area = float(image.shape[0] * image.shape[1])
    min_area = image_area * float(minimum_head_area_ratio)
    components: list[tuple[int, int, int, int]] = []
    for cnt in contours:
        if cv2.contourArea(cnt) < min_area:
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        components.append((int(x), int(y), int(w), int(h)))
    return components


def detect_head_bbox(image: np.ndarray, minimum_head_area_ratio: float = 0.10) -> tuple[int, int, int, int] | None:
    components = detect_head_components(image, minimum_head_area_ratio)
    if not components:
        return None
    return max(components, key=lambda box: box[2] * box[3])
