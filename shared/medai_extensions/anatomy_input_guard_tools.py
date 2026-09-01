"""Technical and body-region guardrails for experimental Anatomy radiographs.

These checks flag questionable inputs for review. They never suppress a model
finding and they do not claim to identify the imaged body region.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class AnatomyInputGuardConfig:
    enabled: bool = True
    minimum_short_side: int = 256
    minimum_dynamic_range: float = 35.0
    colorfulness_threshold: float = 24.0
    mean_saturation_threshold: float = 45.0
    high_saturation_ratio_threshold: float = 0.015
    minimum_aspect_ratio: float = 0.30
    maximum_aspect_ratio: float = 3.20


@dataclass(frozen=True)
class AnatomyInputGuardResult:
    flagged: bool
    status: str
    reasons: tuple[str, ...]
    width: int
    height: int
    dynamic_range: float
    colorfulness: float
    mean_saturation: float
    high_saturation_ratio: float
    aspect_ratio: float
    region_verified: bool = False
    region_status: str = "UNVERIFIED"


def compute_colorfulness(image: np.ndarray) -> float:
    pixels = image.astype(np.float32)
    blue, green, red = cv2.split(pixels)
    red_green = np.abs(red - green)
    yellow_blue = np.abs(0.5 * (red + green) - blue)
    deviation = np.sqrt(np.std(red_green) ** 2 + np.std(yellow_blue) ** 2)
    difference = np.sqrt(np.mean(red_green) ** 2 + np.mean(yellow_blue) ** 2)
    return float(deviation + 0.3 * difference)


def analyze_anatomy_input(
    image: np.ndarray, config: AnatomyInputGuardConfig
) -> AnatomyInputGuardResult:
    if image is None or image.size == 0:
        return AnatomyInputGuardResult(
            True, "REVIEW_INPUT", ("invalid_image",), 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
        )

    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    low, high = np.percentile(gray, (1.0, 99.0))
    dynamic_range = float(high - low)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = hsv[:, :, 1].astype(np.float32)
    colorfulness = compute_colorfulness(image)
    mean_saturation = float(np.mean(saturation))
    high_saturation_ratio = float(np.mean(saturation >= 100.0))
    aspect_ratio = float(width / max(height, 1))

    reasons: list[str] = []
    if min(width, height) < config.minimum_short_side:
        reasons.append("low_spatial_resolution")
    if dynamic_range < config.minimum_dynamic_range:
        reasons.append("low_dynamic_range")
    if colorfulness >= config.colorfulness_threshold:
        reasons.append("high_colorfulness")
    if mean_saturation >= config.mean_saturation_threshold:
        reasons.append("high_mean_saturation")
    if high_saturation_ratio >= config.high_saturation_ratio_threshold:
        reasons.append("high_saturation_ratio")
    if not config.minimum_aspect_ratio <= aspect_ratio <= config.maximum_aspect_ratio:
        reasons.append("extreme_aspect_ratio")

    flagged = bool(reasons) and config.enabled
    return AnatomyInputGuardResult(
        flagged=flagged,
        status="REVIEW_INPUT" if flagged else "PASS_TECHNICAL_REGION_UNVERIFIED",
        reasons=tuple(reasons) if config.enabled else (),
        width=width,
        height=height,
        dynamic_range=round(dynamic_range, 4),
        colorfulness=round(colorfulness, 4),
        mean_saturation=round(mean_saturation, 4),
        high_saturation_ratio=round(high_saturation_ratio, 6),
        aspect_ratio=round(aspect_ratio, 4),
    )
