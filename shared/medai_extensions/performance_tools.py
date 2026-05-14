"""CPU-friendly runtime helpers for MedAI."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np


@dataclass(frozen=True)
class PerformanceConfig:
    cpu_mode: bool = True
    prefer_onnx: bool = False
    enable_resize: bool = True
    max_dimension: int = 960
    normalize_contrast: bool = True
    save_raw_heatmap: bool = True
    export_onnx_on_demand: bool = False
    onnx_path: str = ""
    quantize_onnx: bool = False


def optimize_cpu_runtime() -> None:
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    cv2.setNumThreads(1)


def prepare_image_for_inference(image: np.ndarray, config: PerformanceConfig) -> tuple[np.ndarray, dict]:
    """Apply lightweight preprocessing only."""
    processed = image.copy()
    meta = {
        "original_shape": tuple(image.shape),
        "resized_shape": tuple(image.shape),
        "resize_applied": False,
    }

    if config.enable_resize:
        processed, resized = _resize_if_needed(processed, config.max_dimension)
        meta["resized_shape"] = tuple(processed.shape)
        meta["resize_applied"] = resized

    if config.normalize_contrast:
        processed = _normalize_contrast(processed)

    return processed, meta


def timed_call(fn: Callable, *args, **kwargs):
    started = time.perf_counter()
    result = fn(*args, **kwargs)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return result, round(elapsed_ms, 2)


def write_json(path: str | Path, payload: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with Path(path).open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def export_yolo_to_onnx(
    yolo_factory: Callable[[str], object],
    model_path: str,
    onnx_path: str,
    imgsz: int,
    log,
    quantize: bool = False,
) -> str | None:
    """Export a YOLO model to ONNX and optionally try dynamic quantization."""
    try:
        model = yolo_factory(model_path)
        exported = model.export(format="onnx", imgsz=imgsz, dynamic=False, simplify=True)
        exported_path = str(exported) if exported else onnx_path
        log(f"ONNX export completed: {exported_path}")
    except Exception as exc:
        log(f"ONNX export skipped: {exc}")
        return None

    if quantize:
        try:
            from onnxruntime.quantization import QuantType, quantize_dynamic  # type: ignore

            quantized_path = str(Path(exported_path).with_name(Path(exported_path).stem + "_int8.onnx"))
            quantize_dynamic(exported_path, quantized_path, weight_type=QuantType.QInt8)
            log(f"Dynamic quantization completed: {quantized_path}")
            return quantized_path
        except Exception as exc:
            log(f"ONNX quantization skipped: {exc}")

    return exported_path


def _resize_if_needed(image: np.ndarray, max_dimension: int) -> tuple[np.ndarray, bool]:
    if max_dimension <= 0:
        return image, False
    height, width = image.shape[:2]
    current_max = max(height, width)
    if current_max <= max_dimension:
        return image, False
    scale = max_dimension / float(current_max)
    resized = cv2.resize(image, (int(round(width * scale)), int(round(height * scale))), interpolation=cv2.INTER_AREA)
    return resized, True


def _normalize_contrast(image: np.ndarray) -> np.ndarray:
    if image.ndim == 2:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(image)

    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l_channel = clahe.apply(l_channel)
    normalized = cv2.merge((l_channel, a_channel, b_channel))
    return cv2.cvtColor(normalized, cv2.COLOR_LAB2BGR)

