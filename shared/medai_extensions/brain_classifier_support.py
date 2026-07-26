"""Stage-2 brain classifier support for MedAI detector workflows."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image
from torchvision import models, transforms

from medai_extensions.classifier_gradcam_tools import build_classifier_gradcam


@dataclass(frozen=True)
class Stage2ClassifierConfig:
    enabled: bool = True
    model_path: str = r"C:\Users\USER\Desktop\MEDAI\shared\runs\classify\brain_resnet18_classifier\best_classifier.pt"
    device: str = 'cpu'
    min_detector_confidence_percent: float = 25.0
    crop_margin_ratio: float = 0.10
    save_gradcam: bool = True


@dataclass(frozen=True)
class LoadedBrainClassifier:
    model: torch.nn.Module
    class_names: list[str]
    image_size: int
    device: str


def _make_model(num_classes: int) -> torch.nn.Module:
    model = models.resnet18(weights=None)
    model.fc = torch.nn.Linear(model.fc.in_features, num_classes)
    return model


def load_brain_classifier(model_path: str, device: str) -> LoadedBrainClassifier:
    checkpoint = torch.load(model_path, map_location=device)
    class_names = list(checkpoint['class_names'])
    image_size = int(checkpoint.get('image_size', 224))
    model = _make_model(len(class_names)).to(device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()
    return LoadedBrainClassifier(model=model, class_names=class_names, image_size=image_size, device=device)


def _crop_with_margin(image_bgr: np.ndarray, bbox: tuple[int, int, int, int], margin_ratio: float) -> np.ndarray:
    h, w = image_bgr.shape[:2]
    x1, y1, x2, y2 = bbox
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    mx = int(round(bw * margin_ratio))
    my = int(round(bh * margin_ratio))
    cx1 = max(0, x1 - mx)
    cy1 = max(0, y1 - my)
    cx2 = min(w, x2 + mx)
    cy2 = min(h, y2 + my)
    crop = image_bgr[cy1:cy2, cx1:cx2]
    return crop.copy() if crop.size else image_bgr.copy()


def classify_detection_crop(
    classifier: LoadedBrainClassifier,
    image_bgr: np.ndarray,
    bbox: tuple[int, int, int, int],
    detector_confidence_percent: float,
    config: Stage2ClassifierConfig,
    gradcam_output_path: str | None = None,
) -> dict:
    if detector_confidence_percent < config.min_detector_confidence_percent:
        return {
            'classifier_predicted_class': '',
            'classifier_confidence_percent': 0.0,
            'classifier_review_note': 'Skipped classifier support due to low detector confidence.',
            'classifier_explainability_used': 'skipped',
            'classifier_explainability_warning': '',
        }

    crop_bgr = _crop_with_margin(image_bgr, bbox, config.crop_margin_ratio)
    crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(crop_rgb)
    transform = transforms.Compose([
        transforms.Resize((classifier.image_size, classifier.image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    input_tensor = transform(image).unsqueeze(0).to(classifier.device)
    with torch.no_grad():
        logits = classifier.model(input_tensor)
        probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
    pred_idx = int(np.argmax(probs))
    pred_label = classifier.class_names[pred_idx]
    pred_conf = float(probs[pred_idx] * 100.0)
    explainability_used = 'disabled'
    explainability_warning = ''

    classifier_gradcam_heatmap = None
    if config.save_gradcam and gradcam_output_path:
        # When predicted class is "notumor/normal", GradCAM gradients for that class are
        # near-zero (saturated softmax). Use the highest-probability tumor class instead —
        # this produces a valid localization map and is more clinically useful (shows where
        # anomaly signal exists even in negative cases).
        _no_finding_names = {'notumor', 'no_tumor', 'normal', 'negative', 'healthy'}
        if pred_label.lower() in _no_finding_names and len(classifier.class_names) > 1:
            _tumor_idxs = [i for i, n in enumerate(classifier.class_names)
                           if n.lower() not in _no_finding_names]
            gradcam_cat = int(max(_tumor_idxs, key=lambda i: probs[i])) if _tumor_idxs else pred_idx
        else:
            gradcam_cat = pred_idx
        cam_result = build_classifier_gradcam(classifier.model, input_tensor, crop_rgb, target_category=gradcam_cat)
        explainability_used = cam_result.backend
        explainability_warning = cam_result.warning
        out_path = Path(gradcam_output_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out_path), cv2.cvtColor(cam_result.overlay, cv2.COLOR_RGB2BGR))
        # Return heatmap for projection onto full image
        if cam_result.heatmap is not None and float(cam_result.heatmap.max()) > 0:
            classifier_gradcam_heatmap = cam_result.heatmap.copy()
    return {
        'classifier_predicted_class': pred_label,
        'classifier_confidence_percent': round(pred_conf, 2),
        'classifier_review_note': f'Classifier support suggests {pred_label}.',
        'classifier_explainability_used': explainability_used,
        'classifier_explainability_warning': explainability_warning,
        'classifier_class_probabilities': {name: round(float(prob) * 100.0, 2) for name, prob in zip(classifier.class_names, probs)},
        'classifier_gradcam_heatmap': classifier_gradcam_heatmap,
        'classifier_gradcam_bbox': bbox,
    }
