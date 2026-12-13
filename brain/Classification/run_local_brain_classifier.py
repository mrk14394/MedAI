"""Local brain MRI classification assistant for MedAI.

Purpose:
- stage-2 experimental brain classification branch
- optional Grad-CAM support
- keep outputs readable and clinician-review oriented
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / 'shared'
EXPECTED_PYTHON = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'


def relaunch_with_expected_python() -> None:
    if os.environ.get('MEDAI_BOOTSTRAPPED') == '1':
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ['MEDAI_BOOTSTRAPPED'] = '1'
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))
pydeps = SHARED_ROOT / 'pydeps'
pydeps_cuda = SHARED_ROOT / 'pydeps_cuda'
if pydeps.exists() and str(pydeps) not in sys.path:
    sys.path.append(str(pydeps))
if pydeps_cuda.exists() and str(pydeps_cuda) not in sys.path:
    sys.path.insert(0, str(pydeps_cuda))

from model_registry import registry as _model_registry
_ACTIVE_CLASSIFIER_ROLE = "brain_classification_primary"


import cv2
import numpy as np
import pandas as pd
import torch
from PIL import Image
from torchvision import models, transforms

from medai_extensions.classifier_gradcam_tools import build_classifier_gradcam
from medai_extensions.performance_tools import write_json


@dataclass(frozen=True)
class ClassifierConfig:
    model_path: str = str(_model_registry.model_path(_ACTIVE_CLASSIFIER_ROLE))
    input_folder: str = str(BRAIN_ROOT / 'inputs' / 'brain_images')
    output_folder: str = str(BRAIN_ROOT / 'outputs' / 'brain_classifier_results')
    output_file: str = str(BRAIN_ROOT / 'outputs' / 'brain_classifier_results' / 'Brain_Classifier_Report.xlsx')
    config_file: str = str(BRAIN_ROOT / 'brain_classifier_config.json')
    device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    explainability_mode: str = 'gradcam'
    save_gradcam: bool = True
    patient_id: str = 'BRAIN-CLASSIFIER-DEMO'


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run local brain MRI classification inference.')
    parser.add_argument('--config', default=ClassifierConfig.config_file)
    parser.add_argument('--input', default=None)
    parser.add_argument('--output', default=None)
    parser.add_argument('--model', default=None)
    parser.add_argument('--device', default=None)
    return parser.parse_args()


def load_config() -> ClassifierConfig:
    base = ClassifierConfig()
    path = Path(base.config_file)
    if not path.exists():
        return base
    raw = json.loads(path.read_text(encoding='utf-8'))
    merged = {**asdict(base), **{k: v for k, v in raw.items() if not k.startswith("_")}}
    # Registry fallback: if JSON model_path absent or file missing on disk, use registry
    _raw_model_path = str(merged.get("model_path", "")).strip()
    if not _raw_model_path or not Path(_raw_model_path).exists():
        merged["model_path"] = str(_model_registry.model_path(_ACTIVE_CLASSIFIER_ROLE))
    return ClassifierConfig(**merged)


def make_model(num_classes: int) -> torch.nn.Module:
    model = models.resnet18(weights=None)
    model.fc = torch.nn.Linear(model.fc.in_features, num_classes)
    return model


def make_logger(log_dir: Path):
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f'brain_classifier_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

    def log(message: str) -> None:
        line = f'[{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] {message}'
        print(line)
        with log_path.open('a', encoding='utf-8') as fh:
            fh.write(line + "\n")

    return log, log_path


def image_files(folder: Path) -> list[Path]:
    valid = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    folder.mkdir(parents=True, exist_ok=True)
    return sorted(path for path in folder.iterdir() if path.suffix.lower() in valid)


def main() -> None:
    args = parse_args()
    config = load_config()
    if args.input:
        config = ClassifierConfig(**{**asdict(config), 'input_folder': args.input})
    if args.output:
        config = ClassifierConfig(**{**asdict(config), 'output_folder': args.output, 'output_file': str(Path(args.output) / 'Brain_Classifier_Report.xlsx')})
    if args.model:
        config = ClassifierConfig(**{**asdict(config), 'model_path': args.model})
    if args.device:
        config = ClassifierConfig(**{**asdict(config), 'device': args.device})

    checkpoint = torch.load(config.model_path, map_location=config.device)
    class_names = checkpoint['class_names']
    image_size = int(checkpoint.get('image_size', 224))
    model = make_model(len(class_names)).to(config.device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()

    transform = transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    output_dir = Path(config.output_folder)
    heatmap_dir = output_dir / 'gradcam'
    summary_dir = output_dir / 'summaries'
    log, log_path = make_logger(output_dir / 'run_logs')
    output_dir.mkdir(parents=True, exist_ok=True)
    heatmap_dir.mkdir(parents=True, exist_ok=True)
    summary_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for image_path in image_files(Path(config.input_folder)):
        image = Image.open(image_path).convert('RGB')
        image_np = np.array(image)
        input_tensor = transform(image).unsqueeze(0).to(config.device)
        with torch.no_grad():
            logits = model(input_tensor)
            probs = torch.softmax(logits, dim=1)[0].cpu().numpy()
        pred_idx = int(np.argmax(probs))
        pred_label = class_names[pred_idx]
        confidence = float(probs[pred_idx] * 100.0)
        review_needed = True
        explainability_used = 'disabled'
        explainability_warning = ''

        if config.save_gradcam and config.explainability_mode == 'gradcam':
            cam_result = build_classifier_gradcam(model, input_tensor, image_np, target_category=pred_idx)
            explainability_used = cam_result.backend
            explainability_warning = cam_result.warning
            cv2.imwrite(str(heatmap_dir / f'{image_path.stem}_gradcam.png'), cv2.cvtColor(cam_result.overlay, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(heatmap_dir / f'{image_path.stem}_raw_heatmap.png'), np.uint8(np.clip(cam_result.heatmap, 0, 1) * 255))

        summary = {
            'filename': image_path.name,
            'patient_id': config.patient_id,
            'finding': f'AI-assisted classification suggests {pred_label}',
            'predicted_class': pred_label,
            'confidence_percent': round(confidence, 2),
            'review_needed': review_needed,
            'recommendation': 'Radiologist/clinician review advised',
            'explainability_requested': config.explainability_mode,
            'explainability_used': explainability_used,
            'explainability_warning': explainability_warning,
            'disclaimer': 'AI-assisted output only. Not a standalone diagnosis.',
            'class_probabilities': {name: round(float(prob) * 100.0, 2) for name, prob in zip(class_names, probs)},
        }
        write_json(summary_dir / f'{image_path.stem}.json', summary)
        rows.append(summary)
        log(f"[CLASSIFY] {image_path.name} | class={pred_label} | confidence={confidence:.2f}% | explainability={config.explainability_mode}->{explainability_used}")
        if explainability_warning:
            log(f'[WARN] {explainability_warning}')

    if rows:
        pd.DataFrame(rows).to_excel(config.output_file, index=False)
    log(f'Saved classifier report to {config.output_file}')
    log(f'Run log: {log_path}')


if __name__ == '__main__':
    main()
