"""Train a lightweight brain MRI classifier for MedAI.

Design goals:
- PyTorch only
- readable and CPU-friendly defaults
- clean checkpoint for later Grad-CAM use
- stage-2 classifier branch, not main workflow
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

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


import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, models, transforms

try:
    from tqdm.auto import tqdm
except Exception:
    tqdm = None


@dataclass(frozen=True)
class TrainConfig:
    data_root: str = str(MEDAI_ROOT / 'datasets' / 'brain_mri_classification')
    output_dir: str = str(SHARED_ROOT / 'runs' / 'classify' / 'brain_resnet18_classifier')
    epochs: int = 12
    batch_size: int = 16
    image_size: int = 224
    learning_rate: float = 1e-4
    weight_decay: float = 1e-4
    num_workers: int = 0
    val_ratio: float = 0.10
    device: str = 'cuda' if torch.cuda.is_available() else 'cpu'
    seed: int = 42
    use_pretrained: bool = False


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Train a brain MRI classifier for MedAI.')
    parser.add_argument('--data-root', default=TrainConfig.data_root)
    parser.add_argument('--output-dir', default=TrainConfig.output_dir)
    parser.add_argument('--epochs', type=int, default=TrainConfig.epochs)
    parser.add_argument('--batch-size', type=int, default=TrainConfig.batch_size)
    parser.add_argument('--image-size', type=int, default=TrainConfig.image_size)
    parser.add_argument('--learning-rate', type=float, default=TrainConfig.learning_rate)
    parser.add_argument('--weight-decay', type=float, default=TrainConfig.weight_decay)
    parser.add_argument('--num-workers', type=int, default=TrainConfig.num_workers)
    parser.add_argument('--val-ratio', type=float, default=TrainConfig.val_ratio)
    parser.add_argument('--device', default=TrainConfig.device)
    parser.add_argument('--seed', type=int, default=TrainConfig.seed)
    parser.add_argument('--use-pretrained', action='store_true')
    return parser.parse_args()


def make_model(num_classes: int, use_pretrained: bool) -> nn.Module:
    weights = models.ResNet18_Weights.DEFAULT if use_pretrained else None
    model = models.resnet18(weights=weights)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def _compute_confusion_matrix(y_true: list[int], y_pred: list[int], num_classes: int) -> list[list[int]]:
    matrix = [[0 for _ in range(num_classes)] for _ in range(num_classes)]
    for truth, pred in zip(y_true, y_pred):
        if 0 <= truth < num_classes and 0 <= pred < num_classes:
            matrix[truth][pred] += 1
    return matrix


def _weighted_precision_recall_f1(y_true: list[int], y_pred: list[int], num_classes: int) -> tuple[float, float, float]:
    supports = [0 for _ in range(num_classes)]
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []

    for cls in range(num_classes):
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == cls and p == cls)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != cls and p == cls)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == cls and p != cls)
        support = sum(1 for t in y_true if t == cls)
        supports[cls] = support
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        precisions.append(precision)
        recalls.append(recall)
        f1s.append(f1)

    total_support = max(sum(supports), 1)
    weighted_precision = sum(p * s for p, s in zip(precisions, supports)) / total_support
    weighted_recall = sum(r * s for r, s in zip(recalls, supports)) / total_support
    weighted_f1 = sum(f * s for f, s in zip(f1s, supports)) / total_support
    return float(weighted_precision), float(weighted_recall), float(weighted_f1)


def evaluate(model: nn.Module, loader: DataLoader, criterion: nn.Module, device: str) -> dict:
    model.eval()
    losses: list[float] = []
    y_true: list[int] = []
    y_pred: list[int] = []
    num_classes = len(getattr(loader.dataset, 'dataset', loader.dataset).classes)
    with torch.no_grad():
        for inputs, labels in loader:
            inputs = inputs.to(device)
            labels = labels.to(device)
            logits = model(inputs)
            loss = criterion(logits, labels)
            preds = torch.argmax(logits, dim=1)
            losses.append(float(loss.item()))
            y_true.extend(labels.cpu().tolist())
            y_pred.extend(preds.cpu().tolist())
    accuracy = float(sum(1 for t, p in zip(y_true, y_pred) if t == p) / max(len(y_true), 1)) if y_true else 0.0
    precision, recall, f1 = _weighted_precision_recall_f1(y_true, y_pred, num_classes)
    return {
        'loss': float(np.mean(losses)) if losses else 0.0,
        'accuracy': accuracy,
        'precision_weighted': precision,
        'recall_weighted': recall,
        'f1_weighted': f1,
        'confusion_matrix': _compute_confusion_matrix(y_true, y_pred, num_classes) if y_true else [],
    }


def main() -> None:
    args = parse_args()
    config = TrainConfig(
        data_root=args.data_root,
        output_dir=args.output_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        image_size=args.image_size,
        learning_rate=args.learning_rate,
        weight_decay=args.weight_decay,
        num_workers=args.num_workers,
        val_ratio=args.val_ratio,
        device=args.device,
        seed=args.seed,
        use_pretrained=args.use_pretrained,
    )
    set_seed(config.seed)

    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    train_root = Path(config.data_root) / 'Training'
    test_root = Path(config.data_root) / 'Testing'

    train_transform = transforms.Compose([
        transforms.Resize((config.image_size, config.image_size)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_transform = transforms.Compose([
        transforms.Resize((config.image_size, config.image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    full_train = datasets.ImageFolder(str(train_root), transform=train_transform)
    class_names = full_train.classes
    val_size = max(1, int(len(full_train) * config.val_ratio))
    train_size = len(full_train) - val_size
    train_subset, val_subset = random_split(full_train, [train_size, val_size], generator=torch.Generator().manual_seed(config.seed))
    val_subset.dataset = datasets.ImageFolder(str(train_root), transform=eval_transform)
    test_dataset = datasets.ImageFolder(str(test_root), transform=eval_transform)

    train_loader = DataLoader(train_subset, batch_size=config.batch_size, shuffle=True, num_workers=config.num_workers)
    val_loader = DataLoader(val_subset, batch_size=config.batch_size, shuffle=False, num_workers=config.num_workers)
    test_loader = DataLoader(test_dataset, batch_size=config.batch_size, shuffle=False, num_workers=config.num_workers)

    model = make_model(num_classes=len(class_names), use_pretrained=config.use_pretrained).to(config.device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=config.learning_rate, weight_decay=config.weight_decay)

    best_val_acc = -1.0
    history: list[dict] = []
    best_path = output_dir / 'best_classifier.pt'

    for epoch in range(1, config.epochs + 1):
        model.train()
        train_losses: list[float] = []
        for inputs, labels in train_loader:
            inputs = inputs.to(config.device)
            labels = labels.to(config.device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            train_losses.append(float(loss.item()))

        val_metrics = evaluate(model, val_loader, criterion, config.device)
        record = {
            'epoch': epoch,
            'train_loss': float(np.mean(train_losses)) if train_losses else 0.0,
            **{f'val_{k}': v for k, v in val_metrics.items() if k != 'confusion_matrix'},
        }
        history.append(record)
        print(json.dumps(record, ensure_ascii=False))

        if val_metrics['accuracy'] > best_val_acc:
            best_val_acc = val_metrics['accuracy']
            torch.save({
                'model_state_dict': model.state_dict(),
                'class_names': class_names,
                'image_size': config.image_size,
                'architecture': 'resnet18',
                'use_pretrained': config.use_pretrained,
            }, best_path)

    checkpoint = torch.load(best_path, map_location=config.device)
    model.load_state_dict(checkpoint['model_state_dict'])
    test_metrics = evaluate(model, test_loader, criterion, config.device)

    summary = {
        'config': asdict(config),
        'class_names': class_names,
        'best_val_accuracy': best_val_acc,
        'test_metrics': test_metrics,
        'history': history,
    }
    (output_dir / 'training_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print('Saved classifier checkpoint to', best_path)
    print('Saved summary to', output_dir / 'training_summary.json')


if __name__ == '__main__':
    main()
