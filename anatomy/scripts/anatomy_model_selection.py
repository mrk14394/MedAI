"""Bind local Anatomy defaults to a named, hashed experimental checkpoint."""
from __future__ import annotations

import math


def inference_settings(config: dict, model_name: str, metadata: dict, model_hash: str,
                       *, registered_default: bool, conf=None, iou=None, imgsz=None) -> dict:
    if registered_default:
        if config.get("model_name") != model_name:
            raise ValueError("Anatomy config and registry select different models")
        expected = config.get("model_sha256")
        if not expected or expected != metadata.get("sha256") or model_hash != expected:
            raise ValueError("Anatomy checkpoint hash does not match the selected model")
        if metadata.get("lifecycle") != "experimental_candidate_only":
            raise ValueError("Anatomy workflow requires explicit experimental lifecycle")
        if (config["confidence_threshold"] != metadata.get("metrics", {}).get("operating_point_threshold")
                or config["imgsz"] != metadata.get("imgsz")):
            raise ValueError("Anatomy defaults differ from the registered development operating point")
    confidence = config["confidence_threshold"] if conf is None else conf
    overlap = config["iou_threshold"] if iou is None else iou
    size = config["imgsz"] if imgsz is None else imgsz
    maximum = config["max_detections"]
    for value in (confidence, overlap):
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not 0 < value < 1:
            raise ValueError("confidence and IoU thresholds must be finite and between zero and one")
    if type(size) is not int or size < 32 or size % 32:
        raise ValueError("image size must be a positive multiple of 32")
    if type(maximum) is not int or not 1 <= maximum <= 1000:
        raise ValueError("max_detections must be an integer between 1 and 1000")
    matched = registered_default and all((
        confidence == config["confidence_threshold"], overlap == config["iou_threshold"], size == config["imgsz"],
    ))
    return {
        "candidate_model": model_name if registered_default else "CLI_OVERRIDE",
        "display_name": metadata.get("display_name", model_name) if registered_default else "CLI override (unvalidated)",
        "confidence_threshold": float(confidence), "iou_threshold": float(overlap),
        "imgsz": size, "max_detections": maximum, "rect": False,
        "recommended_operating_point_source": config.get("operating_point_source") if matched else None,
        "operating_point_scope": "development_validation_only" if matched else "unvalidated_override",
        "clinical_approval": False, "review_required": True,
    }
