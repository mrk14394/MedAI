"""Input/domain guard helpers for MedAI.

Purpose:
- Catch non-standard brain images before low-confidence findings become misleading.
- Keep the logic lightweight and CPU-friendly for older hospital computers.
- Focus on practical domain mismatch signals such as colorfulness and high saturation.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class DomainGuardConfig:
    enabled: bool = True
    colorfulness_threshold: float = 24.0
    mean_saturation_threshold: float = 45.0
    high_saturation_ratio_threshold: float = 0.015
    suppress_low_confidence_when_flagged: bool = True
    suppression_confidence_threshold: float = 55.0


@dataclass(frozen=True)
class DomainGuardResult:
    flagged: bool
    reasons: tuple[str, ...]
    colorfulness: float
    mean_saturation: float
    high_saturation_ratio: float


def analyze_brain_input_domain(image: np.ndarray, config: DomainGuardConfig) -> DomainGuardResult:
    if image is None or image.size == 0:
        return DomainGuardResult(True, ("invalid_image",), 0.0, 0.0, 0.0)

    colorfulness = compute_colorfulness(image)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = hsv[:, :, 1].astype(np.float32)
    mean_saturation = float(np.mean(saturation))
    high_saturation_ratio = float(np.mean(saturation >= 100.0))

    reasons: list[str] = []
    if colorfulness >= config.colorfulness_threshold:
        reasons.append("high_colorfulness")
    if mean_saturation >= config.mean_saturation_threshold:
        reasons.append("high_mean_saturation")
    if high_saturation_ratio >= config.high_saturation_ratio_threshold:
        reasons.append("high_saturation_ratio")

    return DomainGuardResult(
        flagged=bool(reasons),
        reasons=tuple(reasons),
        colorfulness=round(colorfulness, 4),
        mean_saturation=round(mean_saturation, 4),
        high_saturation_ratio=round(high_saturation_ratio, 6),
    )


def should_suppress_predictions(result: DomainGuardResult, max_confidence_percent: float, config: DomainGuardConfig) -> bool:
    if not config.enabled or not result.flagged:
        return False
    if not config.suppress_low_confidence_when_flagged:
        return False
    return float(max_confidence_percent) < float(config.suppression_confidence_threshold)


def compute_colorfulness(image: np.ndarray) -> float:
    image = image.astype(np.float32)
    b_channel, g_channel, r_channel = cv2.split(image)
    rg = np.abs(r_channel - g_channel)
    yb = np.abs(0.5 * (r_channel + g_channel) - b_channel)
    std_root = np.sqrt(np.std(rg) ** 2 + np.std(yb) ** 2)
    mean_root = np.sqrt(np.mean(rg) ** 2 + np.mean(yb) ** 2)
    return float(std_root + 0.3 * mean_root)
