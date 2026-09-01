"""Train a governed FracAtlas + GRAZ fracture-localization candidate."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import traceback
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNS_ROOT = ROOT / "shared/runs"
DATASET_ID = "anatomy_multisource_v9_yolo"
RUN_FAMILY = RUNS_ROOT / "anatomy/fracture_detection" / DATASET_ID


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data",
        type=Path,
        default=ROOT / f"datasets/{DATASET_ID}/data.yaml",
    )
    parser.add_argument(
        "--base-weights",
        type=Path,
        default=ROOT / "shared/yolo11s.pt",
    )
    parser.add_argument("--run-name", default="yolo11s_img768")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="0")
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--patience", type=int, default=25)
    parser.add_argument("--resume-latest", action="store_true")
    parser.add_argument("--preflight-only", action="store_true")
    return parser.parse_args()


def validate_dataset(data_yaml: Path) -> dict[str, object]:
    dataset = data_yaml.parent
    audit_path = dataset / "build_audit.json"
    manifest_path = dataset / "source_manifest.jsonl"
    if not data_yaml.is_file() or not audit_path.is_file() or not manifest_path.is_file():
        raise FileNotFoundError(
            f"Build {DATASET_ID} first; missing data/audit/manifest under {dataset}"
        )
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if int(audit["graz_patient_audit"].get("cross_split_patients", -1)) != 0:
        raise ValueError("dataset fails the GRAZ patient-isolation gate")
    content = audit["exact_content_audit"]
    if content.get("status") != "passed" or int(content.get("cross_split_hashes", -1)) != 0:
        raise ValueError("dataset requires a completed exact-content split audit")
    if bool(audit["test_policy"].get("materialized_in_candidate", True)):
        raise ValueError("frozen source test cohorts must not be materialized for training")
    for split in ("train", "valid"):
        images = [path for path in (dataset / split / "images").iterdir() if path.is_file()]
        labels = list((dataset / split / "labels").glob("*.txt"))
        expected = int(audit["training_materialization"][f"{split}_images"])
        if len(images) != expected or len(labels) != expected:
            raise ValueError(
                f"{split}: audit expects {expected} pairs, found {len(images)}/{len(labels)}"
            )
    return audit


def latest_resumable_run() -> Path:
    if not RUN_FAMILY.is_dir():
        raise FileNotFoundError(f"no run family exists: {RUN_FAMILY}")
    candidates = sorted(
        (
            run for run in RUN_FAMILY.iterdir()
            if (run / "trainer/weights/last.pt").is_file()
        ),
        key=lambda path: path.name,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"no resumable checkpoint under {RUN_FAMILY}")
    return candidates[0]


def write_failed_manifest(run_dir: Path, error: BaseException) -> None:
    from shared.training_run_layout import finish_run_manifest

    manifest_path = run_dir / "provenance/run_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["traceback"] = traceback.format_exc()
    finish_run_manifest(run_dir, manifest, status="failed", error=str(error))


def main() -> None:
    args = parse_args()
    bootstrap_local_dependencies()
    import torch
    import ultralytics
    from ultralytics import YOLO

    from shared.training_run_layout import (
        begin_run_manifest,
        finish_run_manifest,
        prepare_run_directory,
        write_manifest,
    )

    data = args.data.resolve()
    audit = validate_dataset(data)
    runtime = {
        "torch": torch.__version__,
        "ultralytics": ultralytics.__version__,
        "cuda_available": torch.cuda.is_available(),
        "cuda_runtime": torch.version.cuda,
        "device": (
            torch.cuda.get_device_name(0)
            if args.device != "cpu" and torch.cuda.is_available()
            else "cpu"
        ),
    }
    if args.device != "cpu" and not torch.cuda.is_available():
        raise RuntimeError("CUDA training was requested but PyTorch cannot access the GPU")
    print(json.dumps({"dataset_gate": "passed", "runtime": runtime}, indent=2))
    if args.preflight_only:
        return

    if args.resume_latest:
        run_dir = latest_resumable_run()
        manifest_path = run_dir / "provenance/run_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["status"] = "running"
        manifest["completed_at"] = None
        manifest["error"] = None
        manifest["resume_count"] = int(manifest.get("resume_count", 0)) + 1
        write_manifest(run_dir, manifest)
        checkpoint = run_dir / "trainer/weights/last.pt"
        print(f"[resume] {checkpoint}")
        try:
            YOLO(str(checkpoint)).train(resume=True, device=args.device)
            finish_run_manifest(run_dir, manifest, status="completed", organize=True)
        except BaseException as error:
            write_failed_manifest(run_dir, error)
            raise
        print(f"[complete] {run_dir}")
        return

    base_weights = args.base_weights.resolve()
    if not base_weights.is_file():
        raise FileNotFoundError(base_weights)
    run_dir = prepare_run_directory(
        RUNS_ROOT,
        module="anatomy",
        task="fracture_detection",
        dataset=DATASET_ID,
        run_name=args.run_name,
    )
    parameters = {
        "epochs": args.epochs,
        "imgsz": args.imgsz,
        "batch": args.batch,
        "device": args.device,
        "workers": args.workers,
        "patience": args.patience,
        "optimizer": "AdamW",
        "lr0": 0.001,
        "lrf": 0.01,
        "weight_decay": 0.0005,
        "cos_lr": True,
        "seed": 14394,
        "deterministic": True,
    }
    manifest = begin_run_manifest(
        run_dir,
        module="anatomy",
        task="fracture_detection",
        dataset=DATASET_ID,
        model="YOLO11s",
        parameters=parameters,
        references=[
            "https://doi.org/10.6084/m9.figshare.22363012",
            "https://doi.org/10.6084/m9.figshare.14825193",
            "https://docs.ultralytics.com/tasks/detect/",
        ],
    )
    manifest["runtime"].update(runtime)
    manifest["dataset_audit"] = {
        "path": str(data.parent / "build_audit.json"),
        "source_counts": audit["source_counts"],
        "training_materialization": audit["training_materialization"],
        "graz_patient_audit": audit["graz_patient_audit"],
        "exact_content_audit": audit["exact_content_audit"],
        "hard_limitations": audit["hard_limitations"],
    }
    manifest["base_weights"] = str(base_weights)
    write_manifest(run_dir, manifest)
    shutil.copy2(data, run_dir / "config/data.yaml")
    shutil.copy2(data.parent / "build_audit.json", run_dir / "provenance/dataset_build_audit.json")

    try:
        YOLO(str(base_weights)).train(
            data=str(data),
            epochs=args.epochs,
            patience=args.patience,
            imgsz=args.imgsz,
            batch=args.batch,
            optimizer="AdamW",
            lr0=0.001,
            lrf=0.01,
            weight_decay=0.0005,
            cos_lr=True,
            warmup_epochs=3.0,
            box=9.0,
            cls=0.3,
            dfl=1.5,
            hsv_h=0.0,
            hsv_s=0.0,
            hsv_v=0.12,
            degrees=7.0,
            translate=0.08,
            scale=0.25,
            shear=0.0,
            perspective=0.0,
            fliplr=0.5,
            flipud=0.0,
            mosaic=0.5,
            mixup=0.0,
            close_mosaic=10,
            amp=True,
            device=args.device,
            workers=args.workers,
            project=str(run_dir),
            name="trainer",
            exist_ok=True,
            save_period=10,
            plots=True,
            seed=14394,
            deterministic=True,
            val=True,
            verbose=True,
        )
        finish_run_manifest(run_dir, manifest, status="completed", organize=True)
    except BaseException as error:
        write_failed_manifest(run_dir, error)
        raise
    print(f"[complete] {run_dir}")


if __name__ == "__main__":
    main()
