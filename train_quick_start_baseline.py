"""
Purpose:
    Lightweight trainer for the MedAI quick-start baseline tier.

What it does:
    - Loads `configs/quick_start_baselines.json`
    - Uses existing local dataset folders instead of the heavier archive collection
    - Trains one selected target at a time: brain, wrist, or medical5
    - Supports `--list` and `--dry-run` for safe checking before training
    - Defaults to safer baseline settings (`device=cpu`, `amp=False`, `workers=0`)

Usage examples:
    python train_quick_start_baseline.py --list
    python train_quick_start_baseline.py --target brain --dry-run
    python train_quick_start_baseline.py --target wrist --device 0 --amp
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
CONFIG_PATH = ROOT / "configs" / "quick_start_baselines.json"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()

SHARED_ROOT = ROOT / "shared"
for deps_name in ("pydeps", "pydeps_cuda"):
    deps_path = SHARED_ROOT / deps_name
    if deps_path.exists():
        sys.path.insert(0, str(deps_path))

TARGETS = {
    "brain": {
        "config_key": "brain_detection",
        "default_name": "MedAI_Brain_Baseline",
        "default_epochs": 20,
        "default_batch": 8,
        "default_imgsz": 640,
    },
    "wrist": {
        "config_key": "wrist_detection",
        "default_name": "MedAI_Wrist_Baseline",
        "default_epochs": 15,
        "default_batch": 16,
        "default_imgsz": 640,
    },
    "medical5": {
        "config_key": "mixed_reference",
        "default_name": "MedAI_Medical5_Baseline",
        "default_epochs": 10,
        "default_batch": 8,
        "default_imgsz": 640,
    },
}


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Missing quick-start config: {CONFIG_PATH}")
    with CONFIG_PATH.open("r", encoding="utf-8-sig") as fh:
        return json.load(fh)


def find_data_yaml(dataset_root: Path) -> Path:
    direct = dataset_root / "data.yaml"
    if direct.exists():
        return direct
    matches = list(dataset_root.rglob("data.yaml"))
    if not matches:
        raise FileNotFoundError(f"No data.yaml found under: {dataset_root}")
    return matches[0]


def resolve_target(config: dict, target_name: str) -> dict:
    target_meta = TARGETS[target_name]
    key = target_meta["config_key"]
    block = config[key]
    local_reference = Path(block["local_reference"])
    data_yaml = find_data_yaml(local_reference)
    return {
        "target": target_name,
        "name": target_meta["default_name"],
        "epochs": target_meta["default_epochs"],
        "batch": target_meta["default_batch"],
        "imgsz": target_meta["default_imgsz"],
        "config_key": key,
        "archive_path": block.get("primary") or block.get("medical5") or block.get("xray_binary"),
        "local_reference": local_reference,
        "data_yaml": data_yaml,
    }


def print_target_info(info: dict, args: argparse.Namespace | None = None) -> None:
    print()
    print(f"=== QUICK-START TARGET: {info['target']} ===")
    print(f"Archive source : {info['archive_path']}")
    print(f"Local dataset  : {info['local_reference']}")
    print(f"data.yaml      : {info['data_yaml']}")
    print(f"Run name       : {info['name']}")
    print(f"Epochs         : {info['epochs']}")
    print(f"Batch          : {info['batch']}")
    print(f"Image size     : {info['imgsz']}")
    if args is not None:
        print(f"Device         : {args.device}")
        print(f"AMP            : {args.amp}")
        print(f"Workers        : {args.workers}")


def list_targets(config: dict) -> None:
    print("Available quick-start baseline targets:")
    for target_name in TARGETS:
        info = resolve_target(config, target_name)
        print_target_info(info)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train a MedAI quick-start baseline target.")
    parser.add_argument("--target", choices=sorted(TARGETS.keys()), help="Which quick-start target to train.")
    parser.add_argument("--epochs", type=int, help="Override default epochs.")
    parser.add_argument("--batch", type=int, help="Override default batch size.")
    parser.add_argument("--imgsz", type=int, help="Override default image size.")
    parser.add_argument("--model", default="yolov8n.pt", help="Ultralytics model checkpoint.")
    parser.add_argument("--name", help="Override Ultralytics run name.")
    parser.add_argument("--device", default="cpu", help="Training device. Use `cpu` for stability or `0` for the first CUDA device.")
    parser.add_argument("--workers", type=int, default=0, help="Dataloader workers for safer local runs.")
    parser.add_argument("--amp", action="store_true", help="Enable AMP. Off by default for safer quick-start runs.")
    parser.add_argument("--list", action="store_true", help="List available quick-start targets.")
    parser.add_argument("--dry-run", action="store_true", help="Print resolved training settings and exit.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config()

    if args.list:
        list_targets(config)
        return

    if not args.target:
        list_targets(config)
        print("\nTip: rerun with --target brain or --target wrist or --target medical5")
        return

    info = resolve_target(config, args.target)
    if args.epochs:
        info["epochs"] = args.epochs
    if args.batch:
        info["batch"] = args.batch
    if args.imgsz:
        info["imgsz"] = args.imgsz
    if args.name:
        info["name"] = args.name

    print_target_info(info, args)

    if args.dry_run:
        print("Dry run only. No training started.")
        return

    print("\nStarting quick-start baseline training...")
    from ultralytics import YOLO

    model = YOLO(args.model)
    model.train(
        data=str(info["data_yaml"]),
        epochs=info["epochs"],
        imgsz=info["imgsz"],
        batch=info["batch"],
        name=info["name"],
        device=args.device,
        workers=args.workers,
        amp=args.amp,
    )


if __name__ == "__main__":
    main()
