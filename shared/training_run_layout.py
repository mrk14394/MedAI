"""Governed, human-readable layout for MedAI training runs.

The helper keeps third-party trainer output recoverable while separating the
artifacts people commonly inspect: configuration, provenance, metrics, plots,
checkpoints, logs, and evaluation results.
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


RUN_DIRECTORIES = (
    "config",
    "provenance",
    "metrics",
    "figures",
    "checkpoints",
    "logs",
    "evaluation",
    "trainer",
)


def _safe_component(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-.")
    if not cleaned:
        raise ValueError("run path component cannot be empty")
    return cleaned


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def prepare_run_directory(
    runs_root: Path,
    *,
    module: str,
    task: str,
    dataset: str,
    run_name: str,
    timestamp: str | None = None,
) -> Path:
    """Create a non-overwriting governed run directory and its standard tree."""
    leaf = f"{_safe_component(timestamp or utc_timestamp())}_{_safe_component(run_name)}"
    run_dir = (
        Path(runs_root)
        / _safe_component(module)
        / _safe_component(task)
        / _safe_component(dataset)
        / leaf
    )
    if run_dir.exists():
        raise FileExistsError(f"training run already exists: {run_dir}")
    for name in RUN_DIRECTORIES:
        (run_dir / name).mkdir(parents=True, exist_ok=False)
    return run_dir


def runtime_fingerprint() -> dict[str, Any]:
    return {
        "python": sys.version.split()[0],
        "python_executable": str(Path(sys.executable).resolve()),
        "platform": platform.platform(),
        "process_id": os.getpid(),
    }


def write_manifest(run_dir: Path, manifest: dict[str, Any]) -> Path:
    target = Path(run_dir) / "provenance" / "run_manifest.json"
    target.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target


def begin_run_manifest(
    run_dir: Path,
    *,
    module: str,
    task: str,
    dataset: str,
    model: str,
    parameters: dict[str, Any],
    references: list[str],
) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "status": "running",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
        "module": module,
        "task": task,
        "dataset": dataset,
        "model": model,
        "parameters": parameters,
        "references": references,
        "runtime": runtime_fingerprint(),
        "artifact_index": {},
    }
    write_manifest(run_dir, manifest)
    return manifest


def _move_if_present(source: Path, destination: Path) -> Path | None:
    if not source.exists():
        return None
    if destination.exists():
        raise FileExistsError(f"refusing to overwrite training artifact: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    return destination


def organize_ultralytics_artifacts(run_dir: Path) -> dict[str, list[str]]:
    """Move completed Ultralytics artifacts into the governed folder layout.

    This runs only after training returns successfully. If training is interrupted,
    the native ``trainer`` directory remains intact and can still be inspected.
    """
    run_dir = Path(run_dir)
    trainer = run_dir / "trainer"
    if not trainer.is_dir():
        raise FileNotFoundError(f"Ultralytics output directory is missing: {trainer}")

    moves: list[tuple[Path, Path]] = []
    for weight in sorted((trainer / "weights").glob("*")) if (trainer / "weights").is_dir() else []:
        if weight.is_file():
            moves.append((weight, run_dir / "checkpoints" / weight.name))
    for image in sorted(trainer.iterdir()):
        if image.is_file() and image.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}:
            moves.append((image, run_dir / "figures" / image.name))
    metrics_names = {
        "results.csv": "epoch_metrics.csv",
        "results.json": "epoch_metrics.json",
    }
    for source_name, destination_name in metrics_names.items():
        moves.append((trainer / source_name, run_dir / "metrics" / destination_name))
    moves.append((trainer / "args.yaml", run_dir / "config" / "ultralytics_args.yaml"))
    for log_file in sorted(trainer.glob("events.out.tfevents.*")):
        moves.append((log_file, run_dir / "logs" / log_file.name))

    for source, destination in moves:
        _move_if_present(source, destination)

    index: dict[str, list[str]] = {}
    for category in RUN_DIRECTORIES:
        directory = run_dir / category
        index[category] = [
            path.relative_to(run_dir).as_posix()
            for path in sorted(directory.rglob("*"))
            if path.is_file()
        ]
    return index


def finish_run_manifest(
    run_dir: Path,
    manifest: dict[str, Any],
    *,
    status: str,
    error: str | None = None,
    organize: bool = False,
) -> Path:
    if status not in {"completed", "failed"}:
        raise ValueError(f"unsupported terminal run status: {status}")
    if organize and status != "completed":
        raise ValueError("artifacts are organized only for completed runs")
    if organize:
        manifest["artifact_index"] = organize_ultralytics_artifacts(run_dir)
    manifest["status"] = status
    manifest["completed_at"] = datetime.now(timezone.utc).isoformat()
    manifest["error"] = error
    return write_manifest(run_dir, manifest)
