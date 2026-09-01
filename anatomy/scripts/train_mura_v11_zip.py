"""Train a ZIP-streaming MURA v1.1 abnormality + anatomy-region model."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import random
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
RUNS_ROOT = ROOT / "shared/runs"
RUN_FAMILY = RUNS_ROOT / "anatomy/abnormality_classification/mura-v1.1"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def bootstrap_local_dependencies() -> None:
    cuda_dependencies = ROOT / "shared/pydeps_cuda"
    dependencies = ROOT / "shared/pydeps"
    if cuda_dependencies.is_dir():
        sys.path.insert(0, str(cuda_dependencies))
    if dependencies.is_dir():
        sys.path.append(str(dependencies))
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))


def parse_args() -> argparse.Namespace:
    from anatomy.scripts.mura_v11_zip import EXPECTED_SHA256

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--expected-sha256", default=EXPECTED_SHA256)
    parser.add_argument(
        "--backbone",
        choices=("densenet169", "densenet121", "resnet50", "resnet18"),
        default="densenet169",
    )
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--image-size", type=int, default=320)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--region-loss-weight", type=float, default=0.2)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--seed", type=int, default=14394)
    parser.add_argument("--run-name", default="densenet169_img320")
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--resume-latest", action="store_true")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument(
        "--acknowledge-stanford-research-terms",
        action="store_true",
        help="Required for training; confirms the operator reviewed the applicable Stanford terms.",
    )
    parser.add_argument("--max-train-images", type=int)
    parser.add_argument("--max-valid-images", type=int)
    return parser.parse_args()


def set_determinism(seed: int, torch: Any) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def binary_metrics(labels: list[int], scores: list[float], threshold: float = 0.5) -> dict[str, float | int | None]:
    if len(labels) != len(scores) or not labels:
        raise ValueError("binary metrics require aligned non-empty labels and scores")
    tp = fp = tn = fn = 0
    for label, score in zip(labels, scores):
        prediction = int(score >= threshold)
        if label == 1 and prediction == 1:
            tp += 1
        elif label == 0 and prediction == 1:
            fp += 1
        elif label == 0:
            tn += 1
        else:
            fn += 1

    def divide(numerator: float, denominator: float) -> float:
        return numerator / denominator if denominator else 0.0

    accuracy = divide(tp + tn, len(labels))
    sensitivity = divide(tp, tp + fn)
    specificity = divide(tn, tn + fp)
    precision = divide(tp, tp + fp)
    f1 = divide(2.0 * precision * sensitivity, precision + sensitivity)
    observed = accuracy
    positive_rate = divide(tp + fp, len(labels))
    prevalence = divide(tp + fn, len(labels))
    expected = positive_rate * prevalence + (1.0 - positive_rate) * (1.0 - prevalence)
    kappa = divide(observed - expected, 1.0 - expected)

    positives = [(score, index) for index, (label, score) in enumerate(zip(labels, scores)) if label == 1]
    negative_count = sum(label == 0 for label in labels)
    auc: float | None = None
    if positives and negative_count:
        ordered = sorted((score, label) for label, score in zip(labels, scores))
        rank = 1
        positive_rank_sum = 0.0
        cursor = 0
        while cursor < len(ordered):
            end = cursor + 1
            while end < len(ordered) and ordered[end][0] == ordered[cursor][0]:
                end += 1
            average_rank = (rank + (rank + end - cursor - 1)) / 2.0
            positive_rank_sum += average_rank * sum(label for _, label in ordered[cursor:end])
            rank += end - cursor
            cursor = end
        positive_count = len(positives)
        auc = (
            positive_rank_sum - positive_count * (positive_count + 1) / 2.0
        ) / (positive_count * negative_count)
    return {
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": accuracy,
        "sensitivity": sensitivity,
        "specificity": specificity,
        "precision": precision,
        "f1": f1,
        "cohen_kappa": kappa,
        "roc_auc": auc,
    }


def make_transforms(image_size: int):
    from torchvision import transforms

    normalization = transforms.Normalize(
        mean=(0.485, 0.456, 0.406),
        std=(0.229, 0.224, 0.225),
    )
    train = transforms.Compose(
        [
            transforms.RandomResizedCrop(image_size, scale=(0.85, 1.0), ratio=(0.90, 1.10)),
            transforms.RandomRotation(7),
            transforms.ColorJitter(brightness=0.10, contrast=0.10),
            transforms.RandomHorizontalFlip(0.5),
            transforms.ToTensor(),
            normalization,
        ]
    )
    valid = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            normalization,
        ]
    )
    return train, valid


def make_dataset_class(torch: Any):
    from PIL import Image

    class MuraZipDataset(torch.utils.data.Dataset):
        def __init__(self, archive: Path, records: list[Any], transform: Any, region_to_index: dict[str, int]):
            self.archive_path = str(Path(archive).resolve())
            self.records = records
            self.transform = transform
            self.region_to_index = region_to_index
            self._archive: zipfile.ZipFile | None = None

        def __len__(self) -> int:
            return len(self.records)

        def _handle(self) -> zipfile.ZipFile:
            if self._archive is None:
                self._archive = zipfile.ZipFile(self.archive_path)
            return self._archive

        def __getitem__(self, index: int):
            record = self.records[index]
            payload = self._handle().read(record.image_path)
            with Image.open(io.BytesIO(payload)) as image:
                tensor = self.transform(image.convert("RGB"))
            return (
                tensor,
                torch.tensor(float(record.label), dtype=torch.float32),
                torch.tensor(self.region_to_index[record.region], dtype=torch.long),
                record.study_path,
                record.region,
            )

        def __getstate__(self):
            state = self.__dict__.copy()
            state["_archive"] = None
            return state

        def __del__(self):
            if self._archive is not None:
                self._archive.close()

    return MuraZipDataset


def make_model(backbone_name: str, pretrained: bool, torch: Any):
    from torchvision import models

    nn = torch.nn
    weights: Any = None
    if backbone_name == "densenet169":
        weights = models.DenseNet169_Weights.DEFAULT if pretrained else None
        backbone = models.densenet169(weights=weights)
        feature_count = backbone.classifier.in_features
        encoder = nn.Sequential(
            backbone.features,
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
        )
    elif backbone_name == "densenet121":
        weights = models.DenseNet121_Weights.DEFAULT if pretrained else None
        backbone = models.densenet121(weights=weights)
        feature_count = backbone.classifier.in_features
        encoder = nn.Sequential(
            backbone.features,
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
        )
    elif backbone_name == "resnet50":
        weights = models.ResNet50_Weights.DEFAULT if pretrained else None
        backbone = models.resnet50(weights=weights)
        feature_count = backbone.fc.in_features
        encoder = nn.Sequential(*list(backbone.children())[:-1], nn.Flatten())
    else:
        weights = models.ResNet18_Weights.DEFAULT if pretrained else None
        backbone = models.resnet18(weights=weights)
        feature_count = backbone.fc.in_features
        encoder = nn.Sequential(*list(backbone.children())[:-1], nn.Flatten())

    class MultiTaskModel(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.encoder = encoder
            self.dropout = nn.Dropout(0.20)
            self.abnormality_head = nn.Linear(feature_count, 1)
            self.region_head = nn.Linear(feature_count, 7)

        def forward(self, images):
            features = self.dropout(self.encoder(images))
            return self.abnormality_head(features).squeeze(1), self.region_head(features)

    return MultiTaskModel()


def evaluate(model: Any, loader: Any, abnormality_loss: Any, region_loss: Any, region_weight: float, device: Any, torch: Any) -> dict[str, Any]:
    model.eval()
    total_loss = 0.0
    image_labels: list[int] = []
    image_scores: list[float] = []
    region_correct = region_total = 0
    studies: dict[str, dict[str, Any]] = {}
    with torch.inference_mode():
        for images, labels, regions, study_paths, region_names in loader:
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            regions = regions.to(device, non_blocking=True)
            logits, region_logits = model(images)
            loss = abnormality_loss(logits, labels) + region_weight * region_loss(region_logits, regions)
            total_loss += float(loss.item()) * images.shape[0]
            probabilities = torch.sigmoid(logits).detach().cpu().tolist()
            batch_labels = labels.detach().cpu().int().tolist()
            predictions = region_logits.argmax(dim=1)
            region_correct += int((predictions == regions).sum().item())
            region_total += int(regions.numel())
            image_scores.extend(float(value) for value in probabilities)
            image_labels.extend(int(value) for value in batch_labels)
            for study, region_name, label, probability in zip(
                study_paths,
                region_names,
                batch_labels,
                probabilities,
            ):
                bucket = studies.setdefault(
                    study,
                    {"label": int(label), "region": region_name, "probabilities": []},
                )
                if bucket["label"] != int(label) or bucket["region"] != region_name:
                    raise ValueError(f"inconsistent study metadata during validation: {study}")
                bucket["probabilities"].append(float(probability))
    study_labels = [int(bucket["label"]) for bucket in studies.values()]
    study_scores = [sum(bucket["probabilities"]) / len(bucket["probabilities"]) for bucket in studies.values()]
    per_region: dict[str, dict[str, Any]] = {}
    for region in sorted({str(bucket["region"]) for bucket in studies.values()}):
        region_buckets = [bucket for bucket in studies.values() if bucket["region"] == region]
        per_region[region] = binary_metrics(
            [int(bucket["label"]) for bucket in region_buckets],
            [sum(bucket["probabilities"]) / len(bucket["probabilities"]) for bucket in region_buckets],
        )
        per_region[region]["studies"] = len(region_buckets)
    return {
        "loss": total_loss / len(loader.dataset),
        "region_accuracy": region_correct / region_total if region_total else 0.0,
        "image": binary_metrics(image_labels, image_scores),
        "study": binary_metrics(study_labels, study_scores),
        "per_region_study": per_region,
        "study_count": len(studies),
    }


def plot_curves(csv_path: Path, output: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        return
    epochs = [int(row["epoch"]) for row in rows]
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(epochs, [float(row["train_loss"]) for row in rows], label="train")
    axes[0].plot(epochs, [float(row["valid_loss"]) for row in rows], label="valid")
    axes[0].set_title("Loss")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()
    axes[1].plot(epochs, [float(row["study_kappa"]) for row in rows], label="study kappa")
    axes[1].plot(epochs, [float(row["study_auc"]) for row in rows], label="study ROC AUC")
    axes[1].plot(epochs, [float(row["region_accuracy"]) for row in rows], label="region accuracy")
    axes[1].set_title("Validation metrics")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()
    figure.tight_layout()
    figure.savefig(output, dpi=180)
    plt.close(figure)


def latest_resumable_run() -> Path:
    if not RUN_FAMILY.is_dir():
        raise FileNotFoundError(RUN_FAMILY)
    candidates = sorted(
        (run for run in RUN_FAMILY.iterdir() if (run / "checkpoints/last.pt").is_file()),
        key=lambda path: path.name,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"no resumable MURA checkpoint under {RUN_FAMILY}")
    return candidates[0]


def artifact_index(run_dir: Path) -> dict[str, list[str]]:
    categories = ("config", "provenance", "metrics", "figures", "checkpoints", "logs", "evaluation")
    return {
        category: [
            path.relative_to(run_dir).as_posix()
            for path in sorted((run_dir / category).rglob("*"))
            if path.is_file()
        ]
        for category in categories
    }


def main() -> None:
    args = parse_args()
    from anatomy.scripts.mura_v11_zip import REGIONS, audit_archive

    audit, records = audit_archive(
        args.archive,
        expected_sha256=args.expected_sha256,
        compute_sha256=True,
    )
    print(json.dumps({"dataset_gate": "passed", "splits": audit["splits"]}, indent=2))
    if args.preflight_only:
        return
    if not args.acknowledge_stanford_research_terms:
        raise PermissionError(
            "Training is blocked until --acknowledge-stanford-research-terms is supplied. "
            "This flag does not grant or expand license rights."
        )

    bootstrap_local_dependencies()
    import torch
    from torch.utils.data import DataLoader

    from shared.training_run_layout import (
        begin_run_manifest,
        finish_run_manifest,
        prepare_run_directory,
        write_manifest,
    )

    set_determinism(args.seed, torch)
    if args.device.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable")
    device = torch.device(args.device)
    train_records = [record for record in records if record.split == "train"]
    valid_records = [record for record in records if record.split == "valid"]
    if args.max_train_images:
        train_records = train_records[: args.max_train_images]
    if args.max_valid_images:
        valid_records = valid_records[: args.max_valid_images]
    region_to_index = {region: index for index, region in enumerate(REGIONS)}
    train_transform, valid_transform = make_transforms(args.image_size)
    dataset_class = make_dataset_class(torch)
    train_dataset = dataset_class(args.archive, train_records, train_transform, region_to_index)
    valid_dataset = dataset_class(args.archive, valid_records, valid_transform, region_to_index)
    generator = torch.Generator().manual_seed(args.seed)
    loader_parameters = {
        "batch_size": args.batch,
        "num_workers": args.workers,
        "pin_memory": device.type == "cuda",
        "persistent_workers": args.workers > 0,
    }
    train_loader = DataLoader(train_dataset, shuffle=True, generator=generator, **loader_parameters)
    valid_loader = DataLoader(valid_dataset, shuffle=False, **loader_parameters)

    model = make_model(args.backbone, not args.no_pretrained, torch).to(device)
    positive_images = sum(record.label for record in train_records)
    negative_images = len(train_records) - positive_images
    positive_weight = negative_images / positive_images if positive_images else 1.0
    abnormality_loss = torch.nn.BCEWithLogitsLoss(
        pos_weight=torch.tensor([positive_weight], device=device)
    )
    region_loss = torch.nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(args.epochs, 1))
    scaler = torch.amp.GradScaler(device.type, enabled=device.type == "cuda")

    if args.resume_latest:
        run_dir = latest_resumable_run()
        checkpoint = torch.load(run_dir / "checkpoints/last.pt", map_location=device, weights_only=False)
        if checkpoint["backbone"] != args.backbone or checkpoint["image_size"] != args.image_size:
            raise ValueError("resume backbone/image-size does not match checkpoint")
        model.load_state_dict(checkpoint["model"])
        optimizer.load_state_dict(checkpoint["optimizer"])
        scheduler.load_state_dict(checkpoint["scheduler"])
        scaler.load_state_dict(checkpoint["scaler"])
        start_epoch = int(checkpoint["epoch"]) + 1
        best_kappa = float(checkpoint["best_kappa"])
        stale_epochs = int(checkpoint["stale_epochs"])
        manifest_path = run_dir / "provenance/run_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["status"] = "running"
        manifest["completed_at"] = None
        manifest["error"] = None
        manifest["resume_count"] = int(manifest.get("resume_count", 0)) + 1
        write_manifest(run_dir, manifest)
    else:
        run_dir = prepare_run_directory(
            RUNS_ROOT,
            module="anatomy",
            task="abnormality_classification",
            dataset="mura-v1.1",
            run_name=args.run_name,
        )
        start_epoch = 1
        best_kappa = -math.inf
        stale_epochs = 0
        parameters = {
            "backbone": args.backbone,
            "pretrained": not args.no_pretrained,
            "epochs": args.epochs,
            "image_size": args.image_size,
            "batch": args.batch,
            "workers": args.workers,
            "learning_rate": args.learning_rate,
            "weight_decay": args.weight_decay,
            "region_loss_weight": args.region_loss_weight,
            "patience": args.patience,
            "seed": args.seed,
            "fixed_threshold": 0.5,
        }
        manifest = begin_run_manifest(
            run_dir,
            module="anatomy",
            task="abnormality_classification",
            dataset="mura-v1.1",
            model=args.backbone,
            parameters=parameters,
            references=audit["references"],
        )
        manifest["archive_audit"] = audit
        manifest["license_acknowledgement"] = {
            "stanford_research_terms_flag": True,
            "note": "Operator acknowledgement recorded; no license rights are inferred or expanded.",
        }
        write_manifest(run_dir, manifest)
        (run_dir / "provenance/archive_audit.json").write_text(
            json.dumps(audit, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        with (run_dir / "provenance/dataset_index.jsonl").open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record.__dict__, ensure_ascii=False) + "\n")
        (run_dir / "config/training_config.json").write_text(
            json.dumps(parameters, indent=2) + "\n",
            encoding="utf-8",
        )

    metrics_path = run_dir / "metrics/epoch_metrics.csv"
    fields = (
        "epoch",
        "learning_rate",
        "train_loss",
        "valid_loss",
        "image_auc",
        "image_kappa",
        "study_auc",
        "study_kappa",
        "study_sensitivity",
        "study_specificity",
        "region_accuracy",
    )
    try:
        for epoch in range(start_epoch, args.epochs + 1):
            model.train()
            running_loss = 0.0
            for step, (images, labels, regions, _studies, _region_names) in enumerate(train_loader, 1):
                images = images.to(device, non_blocking=True)
                labels = labels.to(device, non_blocking=True)
                regions = regions.to(device, non_blocking=True)
                optimizer.zero_grad(set_to_none=True)
                with torch.amp.autocast(device_type=device.type, enabled=device.type == "cuda"):
                    logits, region_logits = model(images)
                    loss = abnormality_loss(logits, labels) + args.region_loss_weight * region_loss(region_logits, regions)
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                running_loss += float(loss.item()) * images.shape[0]
                if step % 250 == 0 or step == len(train_loader):
                    print(
                        f"epoch={epoch}/{args.epochs} step={step}/{len(train_loader)} "
                        f"loss={running_loss / (step * args.batch):.5f}",
                        flush=True,
                    )
            train_loss = running_loss / len(train_dataset)
            validation = evaluate(
                model,
                valid_loader,
                abnormality_loss,
                region_loss,
                args.region_loss_weight,
                device,
                torch,
            )
            row = {
                "epoch": epoch,
                "learning_rate": optimizer.param_groups[0]["lr"],
                "train_loss": train_loss,
                "valid_loss": validation["loss"],
                "image_auc": validation["image"]["roc_auc"] or 0.0,
                "image_kappa": validation["image"]["cohen_kappa"],
                "study_auc": validation["study"]["roc_auc"] or 0.0,
                "study_kappa": validation["study"]["cohen_kappa"],
                "study_sensitivity": validation["study"]["sensitivity"],
                "study_specificity": validation["study"]["specificity"],
                "region_accuracy": validation["region_accuracy"],
            }
            write_header = not metrics_path.exists()
            with metrics_path.open("a", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                if write_header:
                    writer.writeheader()
                writer.writerow(row)
            (run_dir / "metrics/latest_validation.json").write_text(
                json.dumps(validation, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            current_kappa = float(validation["study"]["cohen_kappa"])
            improved = current_kappa > best_kappa
            if improved:
                best_kappa = current_kappa
                stale_epochs = 0
            else:
                stale_epochs += 1
            checkpoint = {
                "epoch": epoch,
                "backbone": args.backbone,
                "image_size": args.image_size,
                "regions": list(REGIONS),
                "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "scheduler": scheduler.state_dict(),
                "scaler": scaler.state_dict(),
                "best_kappa": best_kappa,
                "stale_epochs": stale_epochs,
                "archive_sha256": audit["archive_sha256"],
                "validation": validation,
            }
            torch.save(checkpoint, run_dir / "checkpoints/last.pt")
            if improved:
                torch.save(checkpoint, run_dir / "checkpoints/best.pt")
            plot_curves(metrics_path, run_dir / "figures/training_curves.png")
            scheduler.step()
            print(json.dumps(row, indent=2), flush=True)
            if stale_epochs >= args.patience:
                print(f"early stopping after {stale_epochs} epochs without study-kappa improvement")
                break
        manifest["artifact_index"] = artifact_index(run_dir)
        manifest["best_study_kappa"] = best_kappa
        manifest["promotion_status"] = "candidate_only_no_auto_promotion"
        finish_run_manifest(run_dir, manifest, status="completed")
    except BaseException as error:
        manifest["artifact_index"] = artifact_index(run_dir)
        finish_run_manifest(run_dir, manifest, status="failed", error=str(error))
        raise
    print(f"[complete] {run_dir}")


if __name__ == "__main__":
    main()
