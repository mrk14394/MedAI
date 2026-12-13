"""Detection-specific native Grad-CAM for the local Anatomy YOLO11 runtime.

This is an explanation of ONE retained detection's pre-sigmoid class score,
not segmentation, calibrated risk, or proof of a correct prediction. No box
mask, spatial prior, absolute-gradient fallback, or synthetic hotspot is used.
The final neck feature is detached and replayed through its classification
branch: this gives the same d(score)/d(feature) without storing a backbone
backpropagation graph. Parameters, parameter gradients and training flags are
never changed. See docs/design/ANATOMY_GRADCAM_20260903.md for references.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
import torch
from ultralytics.data.augment import LetterBox
from ultralytics.utils.ops import scale_boxes, xywh2xyxy

IMPLEMENTATION_VERSION = "anatomy-native-gradcam-v1"
REFERENCES = [
    "https://arxiv.org/abs/1610.02391",
    "https://arxiv.org/abs/1810.03292",
    "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0299545",
    "https://doi.org/10.3390/cancers15154007",
]
LIMITATIONS = (
    "Coarse, relative positive attribution for the top retained detection only; "
    "not a lesion boundary, probability map, or clinical validation. Other detections "
    "are not explained. Absence of a map does not exclude fracture. "
    "Per-case stability and clinical localization accuracy are not evaluated."
)


@dataclass
class Explanation:
    raw_map: np.ndarray | None
    normalized_map: np.ndarray | None
    metadata: dict[str, Any]


def heatmap_settings(config: dict[str, Any]) -> dict[str, Any]:
    source = config.get("heatmap", {})
    if not isinstance(source, dict):
        raise ValueError("heatmap must be an object")
    method = source.get("method", "gradcam")
    target = source.get("target_policy", "highest_confidence_detection")
    alpha = float(source.get("overlay_alpha", 0.45))
    if method not in {"gradcam", "disabled"}:
        raise ValueError("heatmap.method must be gradcam or disabled; no silent substitution")
    if target != "highest_confidence_detection":
        raise ValueError("Unsupported Grad-CAM target policy")
    if not np.isfinite(alpha) or not 0 <= alpha <= 0.7:
        raise ValueError("heatmap.overlay_alpha must be finite and between 0 and 0.7")
    return {"method": method, "target_policy": target, "overlay_alpha": alpha}


def letterbox_geometry(shape: tuple[int, ...], imgsz: int) -> dict[str, Any]:
    height, width = shape[:2]
    if min(height, width, imgsz) <= 0 or imgsz % 32:
        raise ValueError("Grad-CAM requires a positive square imgsz divisible by 32")
    ratio = min(imgsz / height, imgsz / width)
    resized_w, resized_h = round(width * ratio), round(height * ratio)
    return {
        "original_shape": [height, width], "input_shape": [imgsz, imgsz],
        "resized_shape": [resized_h, resized_w], "scale": ratio,
        "padding_left": round((imgsz - resized_w) / 2 - 0.1),
        "padding_top": round((imgsz - resized_h) / 2 - 0.1),
        "color_order": "RGB", "normalization": "uint8 / 255", "rect": False,
    }


def unletterbox_map(cam: np.ndarray, geometry: dict[str, Any]) -> np.ndarray:
    ih, iw = geometry["input_shape"]
    rh, rw = geometry["resized_shape"]
    top, left = geometry["padding_top"], geometry["padding_left"]
    oh, ow = geometry["original_shape"]
    padded = cv2.resize(cam.astype(np.float32), (iw, ih), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(padded[top:top + rh, left:left + rw], (ow, oh), interpolation=cv2.INTER_LINEAR)


def positive_gradcam(activation: torch.Tensor, gradient: torch.Tensor) -> np.ndarray:
    if activation.ndim != 4 or activation.shape != gradient.shape or activation.shape[0] != 1:
        raise ValueError("Expected matched single-image BCHW activations and gradients")
    if not torch.isfinite(activation).all() or not torch.isfinite(gradient).all():
        raise ValueError("Nonfinite Grad-CAM activation or gradient")
    weights = gradient.detach().float().mean(dim=(2, 3), keepdim=True)
    cam = torch.relu((weights * activation.detach().float()).sum(dim=1))[0]
    return cam.cpu().numpy().astype(np.float32)


def match_detection(decoded: torch.Tensor, prediction: dict[str, Any], geometry: dict[str, Any]) -> tuple[int, float, float]:
    """Match both box AND class score; never substitute the global max anchor."""
    class_id = int(prediction["class_id"])
    if decoded.ndim != 3 or decoded.shape[0] != 1 or not 0 <= class_id < decoded.shape[1] - 4:
        raise ValueError("Unsupported decoded detector shape/class")
    boxes = xywh2xyxy(decoded[0, :4].T.detach().clone())
    boxes = scale_boxes(tuple(geometry["input_shape"]), boxes, tuple(geometry["original_shape"]))
    reference = boxes.new_tensor([prediction[k] for k in ("x1", "y1", "x2", "y2")])
    intersection = (torch.minimum(boxes[:, 2:], reference[2:]) - torch.maximum(boxes[:, :2], reference[:2])).clamp(min=0).prod(dim=1)
    area = (boxes[:, 2:] - boxes[:, :2]).clamp(min=0).prod(dim=1)
    ref_area = (reference[2:] - reference[:2]).clamp(min=0).prod()
    iou = intersection / (area + ref_area - intersection).clamp(min=1e-9)
    score_error = (decoded[0, 4 + class_id].detach() - float(prediction["confidence"])).abs()
    eligible = (iou >= 0.98) & (score_error <= 0.0001) & torch.isfinite(iou) & torch.isfinite(score_error)
    if not eligible.any():
        raise ValueError("No matching pre-NMS detection (IoU >= 0.98 and score delta <= 0.0001 required)")
    rank = torch.where(eligible, iou - score_error, iou.new_full(iou.shape, -1))
    anchor = int(rank.argmax().item())
    return anchor, float(iou[anchor].item()), float(score_error[anchor].item())


def build_detection_gradcam(model: Any, image: np.ndarray, predictions: list[dict[str, Any]], imgsz: int,
                           settings: dict[str, Any] | None = None) -> Explanation:
    started = time.perf_counter()
    settings = heatmap_settings({"heatmap": settings or {}})
    meta: dict[str, Any] = {
        "schema_version": 1, "implementation": IMPLEMENTATION_VERSION,
        "method_requested": settings["method"], "method_used": None,
        "status": "GENERATION_FAILED", "target_policy": settings["target_policy"],
        "stability_status": "NOT_EVALUATED", "clinical_validation": "NOT_VALIDATED",
        "normalization": "ReLU(channel-weighted activation); divide by positive map maximum",
        "box_conditioning": False, "fallback_used": False,
        "limitations": LIMITATIONS, "references": REFERENCES,
    }

    def finish(status: str, message: str, raw=None, normalized=None) -> Explanation:
        meta.update(status=status, message=message, elapsed_ms=round((time.perf_counter() - started) * 1000, 2))
        return Explanation(raw, normalized, meta)

    if settings["method"] == "disabled":
        return finish("DISABLED", "Grad-CAM disabled by configuration; no explanation generated.")
    if not predictions:
        return finish("NO_DETECTION", "No retained detection to explain. This does not exclude fracture.")

    try:
        if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Expected normalized uint8 BGR image from the inference pipeline")
        detector = getattr(model, "model", None)
        layers = getattr(detector, "model", None)
        if layers is None or any(module.training for module in detector.modules()):
            raise ValueError("Grad-CAM requires the already-evaluated native PyTorch detector")
        head = layers[-1]
        if type(head).__name__ != "Detect" or getattr(head, "end2end", False) or getattr(head, "export", False):
            raise ValueError("Unsupported detection head/backend; no substitute heatmap generated")
        if not hasattr(head, "cv3"):
            raise ValueError("Missing YOLO classification branches")
        parameter = next(detector.parameters())
        if parameter.dtype != torch.float32:
            raise ValueError("Grad-CAM requires FP32 inference; reduced precision is not verified")
        geometry = letterbox_geometry(image.shape, int(imgsz))
        meta["preprocessing"] = geometry
        meta["device"] = str(parameter.device)
        prediction_index, prediction = max(enumerate(predictions), key=lambda item: float(item[1]["confidence"]))
        meta["target"] = {"finding_index": prediction_index + 1, **prediction, "score_type": "pre_sigmoid_class_logit"}
        captured: list[torch.Tensor] = []

        def capture(_module, inputs):
            captured.extend(tuple(inputs[0]))

        # Recreate the SAME letterboxed input, retaining no backbone autograd graph.
        with torch.inference_mode(False):
            processed = LetterBox(new_shape=(imgsz, imgsz), auto=False, stride=32)(image=image)
            tensor = torch.from_numpy(np.ascontiguousarray(processed[..., ::-1].transpose(2, 0, 1)))
            tensor = tensor.to(device=parameter.device, dtype=torch.float32).unsqueeze(0) / 255.0
            hook = head.register_forward_pre_hook(capture)
            try:
                with torch.no_grad():
                    output = detector(tensor)
            finally:
                hook.remove()
            if not isinstance(output, tuple) or not isinstance(output[1], dict) or "scores" not in output[1]:
                raise ValueError("Unsupported raw detector output; expected YOLO11 scores dictionary")
            decoded, raw_predictions = output
            anchor, matched_iou, score_delta = match_detection(decoded, prediction, geometry)
            offset = 0
            level = None
            for i, feature in enumerate(captured):
                count = feature.shape[-2] * feature.shape[-1]
                if offset <= anchor < offset + count:
                    level, local_anchor = i, anchor - offset
                    break
                offset += count
            if level is None or len(captured) != len(head.cv3):
                raise ValueError("Cannot map matched anchor to a detector feature level")
            with torch.enable_grad():
                feature = captured[level].detach().clone().requires_grad_(True)
                scores = head.cv3[level](feature).flatten(2)
                class_id = int(prediction["class_id"])
                target = scores[0, class_id, local_anchor]
                expected = raw_predictions["scores"][0, class_id, anchor]
                if not torch.allclose(target.detach(), expected, atol=1e-5, rtol=1e-5):
                    raise ValueError("Replayed class logit differs from the full detector output")
                gradient, = torch.autograd.grad(target, feature, retain_graph=False, create_graph=False)
                cam = positive_gradcam(feature, gradient)
            source_layer = head.f[level]
            meta.update(
                method_used="gradcam", source_layer=f"model.{source_layer}",
                source_layer_type=type(layers[source_layer]).__name__,
                classification_branch=f"model.{len(layers) - 1}.cv3.{level}",
                feature_shape=list(feature.shape), gradient_l1=float(gradient.abs().sum().item()),
                matched_anchor_index=anchor, matched_box_iou=matched_iou, matched_score_delta=score_delta,
                target_logit=float(target.detach().item()),
            )
            raw = unletterbox_map(cam, geometry)
        if not np.isfinite(raw).all():
            raise ValueError("Nonfinite Grad-CAM output")
        peak = float(raw.max())
        meta["raw_positive_peak"] = peak
        if peak <= 1e-12:
            return finish("EMPTY_MAP", "No positive Grad-CAM attribution; no hotspot manufactured.", raw=raw)
        normalized = (raw / peak).astype(np.float32)
        return finish("GENERATED", "Relative positive attribution for the top retained detection only.", raw, normalized)
    except Exception as exc:
        meta["error_type"] = type(exc).__name__
        return finish("GENERATION_FAILED", str(exc))


def render_explanation(image: np.ndarray, explanation: Explanation, alpha: float = 0.45) -> np.ndarray:
    """Label standalone images; zero attribution leaves original pixels unchanged."""
    heat = explanation.normalized_map
    overlay = image.copy()
    if explanation.metadata["status"] == "GENERATED" and heat is not None:
        color = cv2.applyColorMap(np.uint8(np.clip(heat, 0, 1) * 255), cv2.COLORMAP_TURBO)
        amount = np.clip(heat, 0, 1)[..., None] * alpha
        overlay = np.uint8(np.clip(image * (1 - amount) + color * amount, 0, 255))
    # A minimum-size labelled canvas remains legible for small or tall inputs.
    display_width = max(image.shape[1], 680)
    if overlay.shape[1] != display_width:
        overlay = cv2.resize(overlay, (display_width, round(overlay.shape[0] * display_width / overlay.shape[1])))
    footer = np.full((96, display_width, 3), 24, dtype=np.uint8)
    meta = explanation.metadata
    finding = meta.get("target", {}).get("finding_index", "none")
    lines = [f"Grad-CAM: {meta['status']} | target finding: {finding}",
             "Relative attribution only - NOT a probability or lesion boundary",
             "Top detection only; stability untested; clinician review required"]
    for index, line in enumerate(lines):
        cv2.putText(footer, line, (10, 22 + index * 22), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (235, 235, 235), 1, cv2.LINE_AA)
    if heat is not None:
        bar = cv2.applyColorMap(np.tile(np.arange(256, dtype=np.uint8), (10, 1)), cv2.COLORMAP_TURBO)
        footer[81:91, 120:376] = bar
        cv2.putText(footer, "low", (85, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (220, 220, 220), 1)
        cv2.putText(footer, "high (relative)", (385, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (220, 220, 220), 1)
    return np.vstack([overlay, footer])
