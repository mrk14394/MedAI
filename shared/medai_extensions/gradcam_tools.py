"""Grad-CAM helpers for MedAI.

Purpose:
- Expose a dedicated Grad-CAM module without breaking the current workflow.
- Keep non-GradCAM box-derived heatmaps as the stable default.
- Provide a real Grad-CAM path for local PyTorch YOLO detectors when gradients are available.
- Provide an honest fallback when Grad-CAM is not available for the current backend/runtime.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import cv2
import numpy as np

import importlib

from medai_extensions.performance_tools import prepare_image_for_inference


@dataclass(frozen=True)
class ExplainabilityResult:
    heatmap: np.ndarray
    mode_used: str
    warning: str | None


def resolve_explainability_mode(mode: str) -> str:
    key = (mode or "non_gradcam").strip().lower()
    aliases = {
        "non_gradcam": "non_gradcam",
        "legacy_non_gradcam": "non_gradcam",
        "classic_overlay": "non_gradcam",
        "clinical_non_gradcam": "non_gradcam",
        "gradcam": "gradcam",
    }
    return aliases.get(key, "non_gradcam")


def build_explainability_heatmap(
    explainability_mode: str,
    base_heatmap_builder: Callable[[], np.ndarray],
    *,
    model=None,
    image: np.ndarray | None = None,
    predictions: list[dict] | None = None,
    heatmap_config=None,
    performance_config=None,
    model_backend: str = "pytorch",
    inference_imgsz: int | None = None,
) -> ExplainabilityResult:
    """Return a heatmap for the requested explainability mode.

    Modes:
    - `non_gradcam`: existing stable MedAI box-derived heatmap.
    - `gradcam`: real detector Grad-CAM for local PyTorch YOLO models when supported.
      Falls back cleanly to the non-GradCAM heatmap for ONNX or unsupported runtimes.
    """
    mode = resolve_explainability_mode(explainability_mode)
    base_heatmap = base_heatmap_builder()

    if mode != "gradcam":
        return ExplainabilityResult(
            heatmap=base_heatmap,
            mode_used="non_gradcam",
            warning=None,
        )

    if model_backend != "pytorch":
        return ExplainabilityResult(
            heatmap=base_heatmap,
            mode_used="non_gradcam_fallback",
            warning="Grad-CAM is only available for local PyTorch models; using non-GradCAM fallback.",
        )

    try:
        gradcam_heatmap = build_detector_gradcam_heatmap(
            model=model,
            image=image,
            predictions=predictions or [],
            heatmap_config=heatmap_config,
            performance_config=performance_config,
            inference_imgsz=inference_imgsz,
        )
        if gradcam_heatmap is None or float(gradcam_heatmap.max()) <= 0:
            return ExplainabilityResult(
                heatmap=base_heatmap,
                mode_used="non_gradcam_fallback",
                warning="Grad-CAM produced an empty map; using non-GradCAM fallback.",
            )
        return ExplainabilityResult(
            heatmap=gradcam_heatmap,
            mode_used="gradcam",
            warning=None,
        )
    except Exception as exc:
        return ExplainabilityResult(
            heatmap=base_heatmap,
            mode_used="non_gradcam_fallback",
            warning=f"Grad-CAM failed ({exc}); using non-GradCAM fallback.",
        )


def build_detector_gradcam_heatmap(
    *,
    model,
    image: np.ndarray | None,
    predictions: list[dict],
    heatmap_config,
    performance_config,
    inference_imgsz: int | None = None,
) -> np.ndarray | None:
    torch = _load_torch()
    if torch is None or model is None or image is None or performance_config is None:
        return None

    detector = getattr(model, "model", None)
    if detector is None or not hasattr(detector, "model"):
        return None

    layer_index = getattr(heatmap_config, "gradcam_target_layer", -2)
    layers = detector.model
    if not hasattr(layers, "__len__"):
        return None
    if layer_index < 0:
        layer_index = len(layers) + layer_index
    if layer_index < 0 or layer_index >= len(layers):
        return None

    target_layer = layers[layer_index]
    _prepare_detector_for_gradcam(detector)
    processed, meta = prepare_image_for_inference(image, performance_config)
    if inference_imgsz and int(inference_imgsz) > 0 and (processed.shape[0] != int(inference_imgsz) or processed.shape[1] != int(inference_imgsz)):
        processed = cv2.resize(processed, (int(inference_imgsz), int(inference_imgsz)), interpolation=cv2.INTER_LINEAR)
    tensor = _image_to_tensor(processed)
    device = _resolve_model_device(detector)
    tensor = tensor.to(device)
    tensor.requires_grad_(True)

    activations: dict[str, torch.Tensor] = {}
    gradients: dict[str, torch.Tensor] = {}

    def forward_hook(_module, _inputs, output):
        activations["value"] = output
        if hasattr(output, "register_hook"):
            output.register_hook(lambda grad: gradients.__setitem__("value", grad))

    hook_handle = target_layer.register_forward_hook(forward_hook)
    try:
        detector.eval()
        detector.zero_grad(set_to_none=True)
        with torch.enable_grad():
            outputs = detector(tensor)
            target = _select_gradcam_target(outputs, predictions)
            if target is None:
                return None
            target.backward(retain_graph=False)

        activation = activations.get("value")
        gradient = gradients.get("value")
        if activation is None or gradient is None:
            return None

        cam = _compute_gradcam_map(activation, gradient)
        if cam is None:
            return None

        original_h, original_w = image.shape[:2]
        cam = cv2.resize(cam, (original_w, original_h), interpolation=cv2.INTER_LINEAR)
        cam = _condition_cam_on_top_detection(cam, predictions)
        lower = float(getattr(heatmap_config, "lower_percentile", 5.0))
        upper = float(getattr(heatmap_config, "upper_percentile", 99.0))
        normalized = _normalize_heatmap(cam, lower, upper)
        normalized = _retain_explained_gradcam_component(normalized, predictions)
        normalized[normalized < 0.10] = 0.0
        return normalized
    finally:
        hook_handle.remove()
        detector.zero_grad(set_to_none=True)


def _select_gradcam_target(outputs, predictions: list[dict]):
    torch = _load_torch()
    if torch is None:
        return None
    if not isinstance(outputs, tuple) or len(outputs) < 2:
        return None
    aux = outputs[1]
    if not isinstance(aux, dict):
        return None
    scores = aux.get("scores")
    if scores is None or scores.ndim != 3:
        return None

    if predictions:
        top_pred = max(predictions, key=lambda item: float(item.get("confidence", 0.0)))
        class_id = int(top_pred.get("class", 0))
        class_id = max(0, min(class_id, scores.shape[1] - 1))
        class_scores = scores[0, class_id]
        anchor_idx = int(torch.argmax(class_scores).item())
        return class_scores[anchor_idx]

    flat_scores = scores[0].reshape(-1)
    if flat_scores.numel() == 0:
        return None
    return flat_scores[torch.argmax(flat_scores)]


def _compute_gradcam_map(activation, gradient) -> np.ndarray | None:
    torch = _load_torch()
    if torch is None:
        return None
    if activation.ndim != 4 or gradient.ndim != 4:
        return None
    activation = activation.detach()
    gradient = gradient.detach()
    weights = gradient.mean(dim=(2, 3), keepdim=True)
    raw_cam = (weights * activation).sum(dim=1, keepdim=False)
    cam = torch.relu(raw_cam)
    if float(cam.max().item()) <= 0.0:
        cam = raw_cam.abs()
    cam = cam[0].cpu().numpy().astype(np.float32)
    return cam


def _condition_cam_on_top_detection(cam: np.ndarray, predictions: list[dict]) -> np.ndarray:
    """Smooth and softly condition detector Grad-CAM on the explained top finding.

    YOLO detection heads can legitimately use broad image context.  The spatial
    prior keeps that gradient evidence, while suppressing distant anatomy that
    is unrelated to the retained detection shown in the adjacent review tile.
    """
    if cam.size == 0 or not predictions:
        return cam
    height, width = cam.shape[:2]
    top = max(predictions, key=lambda item: float(item.get("confidence", 0.0)))
    center_x = float(top.get("x", width / 2.0))
    center_y = float(top.get("y", height / 2.0))
    box_width = max(float(top.get("width", 0.0)), 1.0)
    box_height = max(float(top.get("height", 0.0)), 1.0)
    blur_sigma = max(3.0, min(height, width) * 0.009)
    smoothed = cv2.GaussianBlur(cam.astype(np.float32), (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    ys, xs = np.indices((height, width), dtype=np.float32)
    sigma_x = max(box_width * 0.95, width * 0.035)
    sigma_y = max(box_height * 1.10, height * 0.035)
    spatial_prior = np.exp(
        -0.5 * (((xs - center_x) / sigma_x) ** 2 + ((ys - center_y) / sigma_y) ** 2)
    ).astype(np.float32)
    spatial_prior[spatial_prior < 0.025] = 0.0
    conditioned = smoothed * spatial_prior
    return cv2.GaussianBlur(conditioned, (0, 0), sigmaX=max(2.0, blur_sigma / 2.0))


def compute_detection_attention_concentration(
    heatmap: np.ndarray,
    predictions: list[dict],
    expansion: float = 2.5,
) -> float:
    """Return the fraction of Grad-CAM mass near the explained top detection."""
    if heatmap.size == 0 or not predictions:
        return 0.0
    total = float(np.clip(heatmap, 0.0, None).sum())
    if total <= 0.0:
        return 0.0
    height, width = heatmap.shape[:2]
    top = max(predictions, key=lambda item: float(item.get("confidence", 0.0)))
    center_x = float(top.get("x", width / 2.0))
    center_y = float(top.get("y", height / 2.0))
    radius_x = max(float(top.get("width", 0.0)) * expansion / 2.0, width * 0.035)
    radius_y = max(float(top.get("height", 0.0)) * expansion / 2.0, height * 0.035)
    ys, xs = np.indices((height, width), dtype=np.float32)
    nearby = (((xs - center_x) / radius_x) ** 2 + ((ys - center_y) / radius_y) ** 2) <= 1.0
    return float(np.clip(np.clip(heatmap, 0.0, None)[nearby].sum() / total, 0.0, 1.0))


def _retain_explained_gradcam_component(
    heatmap: np.ndarray,
    predictions: list[dict],
    activation_threshold: float = 0.18,
) -> np.ndarray:
    """Keep the connected gradient component that overlaps the top detection.

    This prevents percentile scaling from promoting weak, disconnected context
    into several equally prominent red islands in the clinical review image.
    """
    if heatmap.size == 0 or not predictions or float(heatmap.max()) <= 0.0:
        return heatmap
    height, width = heatmap.shape[:2]
    top = max(predictions, key=lambda item: float(item.get("confidence", 0.0)))
    center_x = float(top.get("x", width / 2.0))
    center_y = float(top.get("y", height / 2.0))
    box_width = max(float(top.get("width", 0.0)), 1.0)
    box_height = max(float(top.get("height", 0.0)), 1.0)
    x1 = max(0, int(round(center_x - box_width * 0.75)))
    x2 = min(width, int(round(center_x + box_width * 0.75)))
    y1 = max(0, int(round(center_y - box_height * 0.90)))
    y2 = min(height, int(round(center_y + box_height * 0.90)))

    binary = np.uint8(heatmap >= float(activation_threshold))
    component_count, labels = cv2.connectedComponents(binary, connectivity=8)
    if component_count <= 1:
        return heatmap

    best_label = 0
    best_overlap_mass = 0.0
    for label_index in range(1, component_count):
        component = labels == label_index
        overlap_mass = float(heatmap[y1:y2, x1:x2][component[y1:y2, x1:x2]].sum())
        if overlap_mass > best_overlap_mass:
            best_overlap_mass = overlap_mass
            best_label = label_index
    if best_label == 0 or best_overlap_mass <= 0.0:
        return np.zeros_like(heatmap, dtype=np.float32)

    retained = np.where(labels == best_label, heatmap, 0.0).astype(np.float32)
    retained = cv2.GaussianBlur(retained, (0, 0), sigmaX=2.0, sigmaY=2.0)
    peak = float(retained.max())
    if peak > 0.0:
        retained /= peak
    return retained


def _image_to_tensor(image: np.ndarray):
    torch = _load_torch()
    if torch is None:
        raise RuntimeError("Torch is unavailable")
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    array = rgb.astype(np.float32) / 255.0
    return torch.from_numpy(array).permute(2, 0, 1).unsqueeze(0)


def _resolve_model_device(detector):
    torch = _load_torch()
    if torch is None:
        raise RuntimeError("Torch is unavailable")
    try:
        return next(detector.parameters()).device
    except StopIteration:
        return torch.device("cpu")


def _normalize_heatmap(heatmap: np.ndarray, lower_percentile: float, upper_percentile: float) -> np.ndarray:
    if heatmap.size == 0 or float(np.max(heatmap)) <= 0:
        return np.zeros_like(heatmap, dtype=np.float32)
    low = float(np.percentile(heatmap, lower_percentile))
    high = float(np.percentile(heatmap, upper_percentile))
    if high <= low:
        high = max(float(np.max(heatmap)), low + 1e-6)
    normalized = np.clip((heatmap - low) / (high - low), 0.0, 1.0)
    return normalized.astype(np.float32)


def _load_torch():
    try:
        return importlib.import_module("torch")
    except Exception:
        return None


def _prepare_detector_for_gradcam(detector) -> None:
    torch = _load_torch()
    if torch is None or not hasattr(detector, "model") or len(detector.model) == 0:
        return
    head = detector.model[-1]
    for attr_name in ("anchors", "strides"):
        value = getattr(head, attr_name, None)
        if isinstance(value, torch.Tensor) and torch.is_inference(value):
            setattr(head, attr_name, value.clone())
