"""Classifier-side Grad-CAM helpers for MedAI brain workflows.

Purpose:
- Provide Grad-CAM style explainability for classifier models.
- Prefer jacobgil/pytorch-grad-cam when installed.
- Fall back to a small native Grad-CAM implementation when the package is unavailable.

This module is intentionally small and practical.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import cv2
import numpy as np
import torch


@dataclass(frozen=True)
class ClassifierGradCAMResult:
    heatmap: np.ndarray
    overlay: np.ndarray
    backend: str
    warning: str


def _normalize_cam(cam: np.ndarray) -> np.ndarray:
    cam = np.maximum(cam, 0)
    if cam.max() > 0:
        cam = cam / cam.max()
    return cam.astype(np.float32)


def _overlay_on_rgb(rgb_float: np.ndarray, heatmap: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    heat_uint8 = np.uint8(np.clip(heatmap, 0, 1) * 255)
    color = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)
    color = cv2.cvtColor(color, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    blended = np.clip((1.0 - alpha) * rgb_float + alpha * color, 0, 1)
    return np.uint8(blended * 255)


def _find_default_target_layer(model: torch.nn.Module) -> torch.nn.Module:
    if hasattr(model, 'layer4'):
        layer4 = getattr(model, 'layer4')
        if len(layer4) > 0:
            return layer4[-1]
    for module in reversed(list(model.modules())):
        if isinstance(module, torch.nn.Conv2d):
            return module
    raise ValueError('No suitable convolutional target layer found for classifier Grad-CAM.')


def _native_gradcam(
    model: torch.nn.Module,
    input_tensor: torch.Tensor,
    image_rgb_uint8: np.ndarray,
    target_category: Optional[int] = None,
    target_layer: Optional[torch.nn.Module] = None,
    alpha: float = 0.45,
) -> ClassifierGradCAMResult:
    activations: list[torch.Tensor] = []
    gradients: list[torch.Tensor] = []

    model.eval()
    layer = target_layer or _find_default_target_layer(model)

    def forward_hook(_module: torch.nn.Module, _inputs: tuple[Any, ...], output: torch.Tensor) -> None:
        activations.append(output.detach())

    def backward_hook(_module: torch.nn.Module, _grad_input: tuple[Any, ...], grad_output: tuple[torch.Tensor, ...]) -> None:
        gradients.append(grad_output[0].detach())

    forward_handle = layer.register_forward_hook(forward_hook)
    try:
        backward_handle = layer.register_full_backward_hook(backward_hook)
    except AttributeError:
        backward_handle = layer.register_backward_hook(backward_hook)

    try:
        logits = model(input_tensor)
        if target_category is None:
            target_category = int(torch.argmax(logits, dim=1).item())
        score = logits[:, target_category].sum()
        model.zero_grad(set_to_none=True)
        score.backward(retain_graph=False)
        if not activations or not gradients:
            raise RuntimeError('Failed to capture activations or gradients for native Grad-CAM.')
        acts = activations[-1][0]
        grads = gradients[-1][0]
        weights = grads.mean(dim=(1, 2), keepdim=True)
        cam = (weights * acts).sum(dim=0).cpu().numpy()
        cam = _normalize_cam(cam)
        cam = cv2.resize(cam, (image_rgb_uint8.shape[1], image_rgb_uint8.shape[0]), interpolation=cv2.INTER_LINEAR)
        rgb_float = image_rgb_uint8.astype(np.float32) / 255.0
        overlay = _overlay_on_rgb(rgb_float, cam, alpha=alpha)
        return ClassifierGradCAMResult(heatmap=cam, overlay=overlay, backend='native_gradcam', warning='')
    finally:
        forward_handle.remove()
        backward_handle.remove()


def build_classifier_gradcam(
    model: torch.nn.Module,
    input_tensor: torch.Tensor,
    image_rgb_uint8: np.ndarray,
    target_category: Optional[int] = None,
    use_external_package: bool = True,
    alpha: float = 0.45,
) -> ClassifierGradCAMResult:
    if use_external_package:
        try:
            from pytorch_grad_cam import GradCAM
            from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
            from pytorch_grad_cam.utils.image import show_cam_on_image

            target_layer = _find_default_target_layer(model)
            targets = None if target_category is None else [ClassifierOutputTarget(target_category)]
            # Resize crop to match classifier input size so heatmap and rgb_float dimensions align
            h_in = input_tensor.shape[-2]
            w_in = input_tensor.shape[-1]
            resized_for_overlay = cv2.resize(image_rgb_uint8, (w_in, h_in), interpolation=cv2.INTER_LINEAR)
            rgb_float = resized_for_overlay.astype(np.float32) / 255.0
            with GradCAM(model=model, target_layers=[target_layer]) as cam:
                grayscale_cam = cam(input_tensor=input_tensor, targets=targets)
                heatmap = _normalize_cam(grayscale_cam[0])
                overlay = show_cam_on_image(rgb_float, heatmap, use_rgb=True)
            return ClassifierGradCAMResult(heatmap=heatmap, overlay=overlay, backend='jacobgil_gradcam', warning='')
        except Exception as exc:
            native = _native_gradcam(model, input_tensor, image_rgb_uint8, target_category=target_category, alpha=alpha)
            return ClassifierGradCAMResult(
                heatmap=native.heatmap,
                overlay=native.overlay,
                backend=native.backend,
                warning=f'Fell back to native Grad-CAM because pytorch-grad-cam was unavailable or failed: {exc}',
            )

    return _native_gradcam(model, input_tensor, image_rgb_uint8, target_category=target_category, alpha=alpha)
