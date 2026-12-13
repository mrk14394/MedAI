"""Paired natural/balanced fine-tuning pilot. Validation only; no test or model promotion."""
from __future__ import annotations

import argparse
import csv
import gc
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared/pydeps_cuda"))
sys.path.append(str(ROOT / "shared/pydeps"))
sys.path.insert(0, str(ROOT))

from anatomy_v10_protocol import (
    GATES, SOURCES, EpochSampler, development_index, group_selection, indexed_key,
    selection_key, write_review_queue,
)
from evaluate_anatomy_multisource_v9 import (
    file_sha256, image_key, predict_bounded_cases, runtime_memory,
    validation_subset, write_json,
)

FAMILY = ROOT / "shared/runs/anatomy/fracture_detection/anatomy_v10_balanced_pilot"
DATASET = ROOT / "datasets/anatomy_multisource_v9_yolo"
BASE = ROOT / "shared/runs/anatomy/fracture_detection/anatomy_multisource_v9_yolo/20260901T072658Z_yolo11s_img768/checkpoints/best.pt"
BASE_SHA256 = "78cf62897557c331996642396bf6f4dc4966a92faf9e4e0e7a86243a5c7d523b"
REFERENCES = ["https://doi.org/10.6084/m9.figshare.22363012", "https://doi.org/10.6084/m9.figshare.14825193",
              "https://docs.ultralytics.com/usage/engine/", "https://scikit-learn.org/stable/modules/classification_threshold.html"]


def utc():
    return datetime.now(timezone.utc).isoformat()


def code_hashes():
    return {name: file_sha256(Path(__file__).parent / name) for name in
            (Path(__file__).name, "anatomy_v10_protocol.py", "evaluate_anatomy_multisource_v9.py")}


def resource_guard(min_ram_mib=768):
    import psutil
    available = psutil.virtual_memory().available / 2**20
    if available < min_ram_mib:
        raise RuntimeError(f"Safety stop: available RAM {available:.0f} MiB < {min_ram_mib} MiB")
    battery = psutil.sensors_battery()
    if battery is not None and not battery.power_plugged:
        raise RuntimeError("Safety stop: AC power is disconnected; no automatic retry")


def prepare(smoke: bool) -> Path:
    resource_guard(1400)
    if file_sha256(BASE) != BASE_SHA256:
        raise ValueError("v9 base checkpoint changed")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    experiment = FAMILY / (stamp + ("_engineering_smoke" if smoke else "_paired_3epoch_4096draws"))
    for name in ("config", "provenance", "logs", "metrics", "figures", "review", "baseline", "arms"):
        (experiment / name).mkdir(parents=True, exist_ok=False)
    write_json(experiment / "progress.json", {"stage": "auditing_development_data", "started_at": utc()})
    try:
        records, audit = development_index(DATASET, verify_images=not smoke)
    except BaseException:
        write_json(experiment / "failure.json", {"at": utc(), "status": "development_audit_failed", "traceback": traceback.format_exc()})
        raise
    validation = [row for row in records if row["split"] == "valid"]
    if smoke:
        subset = []
        for source in SOURCES:
            for positive in (False, True):
                pool = [row for row in validation if row["source"] == source and bool(row["instances"]) == positive]
                subset.extend(validation_subset(pool, 16))
        validation = subset
    index = {"train": [row for row in records if row["split"] == "train"], "valid": validation}
    index_path = experiment / "provenance/development_index.json"
    write_json(index_path, index)
    protocol = {
        "version": 1, "created_at": utc(), "smoke_only": smoke, "full_validation": not smoke,
        "base_weights": str(BASE), "base_sha256": BASE_SHA256, "dataset": str(DATASET),
        "development_audit": audit, "development_index_sha256": file_sha256(index_path),
        "code_sha256": code_hashes(), "epochs": 1 if smoke else 3, "draws_per_epoch": 32 if smoke else 4096,
        "seed": 14394, "imgsz": 768, "batch": 4, "device": "0", "workers": 0,
        "arms": ["natural", "balanced"], "learning_rate": 0.0001,
        "threshold_grid": [0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5],
        "gates": GATES, "selection": "one global threshold; maximize worst metric/gate ratio, then macro balanced accuracy, then higher threshold; checkpoint exact ties keep earlier epoch",
        "test_data_opened": False, "clinical_approval": False,
        "governance": "Exploratory pilot motivated by already-observed v9 test failures. No independent-test claim. New independent evaluation required; never auto-promote.",
        "references": REFERENCES,
    }
    write_json(experiment / "config/protocol.json", protocol)
    # A private run-local YAML contains only development paths, with no test key.
    for split in ("train", "valid"):
        (experiment / f"config/{split}.txt").write_text("\n".join(row["image"] for row in index[split]) + "\n", encoding="utf-8")
    (experiment / "config/data.yaml").write_text(
        f"path: {experiment.as_posix()}/config\ntrain: train.txt\nval: valid.txt\nnames:\n  0: fracture\n", encoding="utf-8")
    print(json.dumps({"experiment": str(experiment), "protocol": protocol}), flush=True)
    return experiment


def load_protocol(experiment: Path):
    experiment = experiment.resolve()
    if not experiment.is_relative_to(FAMILY.resolve()):
        raise ValueError("experiment is outside the v10 run family")
    protocol = json.loads((experiment / "config/protocol.json").read_text(encoding="utf-8"))
    index_path = experiment / "provenance/development_index.json"
    if protocol["code_sha256"] != code_hashes() or protocol["development_index_sha256"] != file_sha256(index_path):
        raise ValueError("frozen implementation or development index changed")
    if file_sha256(Path(protocol["base_weights"])) != protocol["base_sha256"]:
        raise ValueError("base checkpoint changed")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    for split, rows in index.items():
        for row in rows:
            if row["split"] != split or split not in {"train", "valid"}:
                raise ValueError("only development images are allowed")
    return protocol, index


def evaluate_groups(weights: Path, output: Path, protocol: dict, index: dict) -> dict:
    import torch
    from ultralytics import YOLO
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    args = SimpleNamespace(imgsz=protocol["imgsz"], batch=protocol["batch"], device=protocol["device"], iou=0.7, match_iou=0.5)
    weight_hash = file_sha256(weights)
    write_json(output / "protocol.json", {"started_at": utc(), "role": "validation_only", "weights": str(weights),
               "weights_sha256": weight_hash, "experiment_protocol": protocol})
    cases, detection = {}, {}
    for source in SOURCES:
        resource_guard()
        directory = output / source
        directory.mkdir()
        images = sorted(Path(row["image"]) for row in index["valid"] if row["source"] == source)
        (directory / "validation_images.txt").write_text("\n".join(path.as_posix() for path in images) + "\n", encoding="utf-8")
        data_yaml = directory / "validation_data.yaml"
        data_yaml.write_text(f"path: {directory.as_posix()}\ntrain: validation_images.txt\nval: validation_images.txt\nnames:\n  0: fracture\n", encoding="utf-8")
        model = YOLO(str(weights))
        standard = model.val(data=str(data_yaml), split="val", conf=0.001, iou=0.7,
                             imgsz=args.imgsz, batch=args.batch, device=args.device, workers=0,
                             plots=True, project=str(directory), name="ultralytics", exist_ok=False, verbose=False)
        detection[source] = {"precision": float(standard.box.mp), "recall": float(standard.box.mr),
                             "mAP50": float(standard.box.map50), "mAP50_95": float(standard.box.map)}
        write_json(directory / "detection_metrics.json", detection[source])
        del standard
        model.predictor = None
        gc.collect()
        torch.cuda.empty_cache()
        cases[source], telemetry = predict_bounded_cases(model, images, directory, args)
        if len(cases[source]) != len(images):
            raise ValueError("incomplete validation cohort")
        del model
        gc.collect()
        torch.cuda.empty_cache()
    report = group_selection(cases, detection)
    report.update({"weights": str(weights), "weights_sha256": weight_hash, "full_validation": protocol["full_validation"],
                   "smoke_only": protocol["smoke_only"], "completed_at": utc(), "elapsed_seconds": time.monotonic() - started})
    write_json(output / "grouped_validation.json", report)
    write_review_queue(cases, report, output / "diagnostic_review_queue.csv")
    print(json.dumps({"grouped_validation": str(output), "selected": report["selected"]}), flush=True)
    return report


def train_arm(experiment: Path, mode: str, protocol: dict, index: dict):
    import torch
    from ultralytics import __version__ as ultralytics_version
    from ultralytics.data.build import InfiniteDataLoader, seed_worker
    from ultralytics.models.yolo.detect import DetectionTrainer
    from shared.training_run_layout import begin_run_manifest, finish_run_manifest

    if ultralytics_version != "8.4.43":
        raise RuntimeError("Custom loader/validation integration must be retested for a different Ultralytics version")
    sampling_mode = mode
    arm = experiment / "arms" / mode
    for name in ("config", "provenance", "metrics", "figures", "checkpoints", "logs", "evaluation", "trainer"):
        (arm / name).mkdir(parents=True, exist_ok=False)
    manifest = begin_run_manifest(arm, module="anatomy", task="fracture_detection", dataset="anatomy_v10_balanced_pilot",
                                  model="YOLO11s", parameters={**protocol, "sampling": mode}, references=REFERENCES)
    allowed = {indexed_key(row["image"]): row for row in index["train"]}

    def record_sampling(epoch, selected, sources):
        write_json(arm / f"provenance/sampling_epoch_{epoch + 1:03d}.json",
                   {"epoch": epoch + 1, "draws": len(selected), "unique_indices": len(set(selected)),
                    "source_counts": dict(Counter(sources[i] for i in selected)), "indices": selected})

    class PilotTrainer(DetectionTrainer):
        selected_report = None
        selected_path = None
        actual_sources = None

        def get_dataloader(self, dataset_path, batch_size=16, rank=-1, mode="train"):
            if mode != "train":
                return super().get_dataloader(dataset_path, batch_size, rank, mode)
            if rank not in {-1, 0} or self.world_size > 1 or self.args.workers != 0 or self.args.rect:
                raise ValueError("pilot requires single GPU, workers=0, rect=False")
            dataset = self.build_dataset(dataset_path, mode, batch_size)
            keys = [indexed_key(path) for path in dataset.im_files]
            if len(keys) != len(allowed) or set(keys) != set(allowed):
                raise ValueError("trainer membership differs from frozen train index")
            sampler = EpochSampler([allowed[key]["source"] for key in keys], sampling_mode,
                                   protocol["draws_per_epoch"], protocol["seed"], record_sampling)
            return InfiniteDataLoader(dataset, batch_size=protocol["batch"], num_workers=0,
                                      sampler=sampler, pin_memory=True, collate_fn=dataset.collate_fn,
                                      worker_init_fn=seed_worker, generator=torch.Generator().manual_seed(protocol["seed"]))

        def preprocess_batch(self, batch):
            if self.batch_size != protocol["batch"] or len(batch["im_file"]) > protocol["batch"]:
                raise RuntimeError("automatic batch change is not allowed in a matched pilot")
            resource_guard()
            if self.actual_sources is None:
                self.actual_sources = Counter()
            for path in batch["im_file"]:
                key = indexed_key(path)
                if key not in allowed:
                    raise ValueError("non-training image reached gradient updates")
                self.actual_sources[allowed[key]["source"]] += 1
            count = sum(self.actual_sources.values())
            if count % 128 == 0:
                write_json(arm / "progress.json", {"stage": "training", "epoch": self.epoch + 1,
                           "draws_completed": count, "draws_total": protocol["draws_per_epoch"],
                           "source_counts": dict(self.actual_sources), "memory": runtime_memory(protocol["device"]), "updated_at": utc()})
            return super().preprocess_batch(batch)

        def validate(self):
            epoch = self.epoch + 1
            if self.loss is None or not torch.isfinite(self.loss).all():
                raise RuntimeError("Nonfinite training loss; no automatic recovery or quality result")
            counts = dict(self.actual_sources or {})
            if sum(counts.values()) != protocol["draws_per_epoch"]:
                raise ValueError("incomplete training epoch; cannot qualify its checkpoint")
            if mode == "balanced" and any(counts.get(source) != protocol["draws_per_epoch"] // 2 for source in SOURCES):
                raise ValueError("actual balanced draw counts differ from protocol")
            write_json(arm / f"provenance/observed_epoch_{epoch:03d}.json", {"source_counts": counts, "epoch": epoch})
            self.actual_sources = Counter()
            weights = arm / f"checkpoints/epoch_{epoch:03d}_evaluated.pt"
            if weights.exists():
                raise FileExistsError("refusing to overwrite an evaluated checkpoint")
            ema = deepcopy(self.ema.ema).half().cpu()
            if not all(torch.isfinite(value).all() for value in ema.state_dict().values() if torch.is_floating_point(value)):
                raise ValueError("nonfinite EMA checkpoint")
            torch.save({"model": ema, "train_args": vars(self.args), "epoch": self.epoch,
                        "version": ultralytics_version, "date": utc()}, weights)
            del ema
            torch.cuda.empty_cache()
            write_json(arm / "progress.json", {"stage": "grouped_validation", "epoch": epoch, "updated_at": utc()})
            report = evaluate_groups(weights, arm / f"evaluation/epoch_{epoch:03d}", protocol, index)
            if self.selected_report is None or selection_key(report) > selection_key(self.selected_report):
                self.selected_report, self.selected_path = report, weights
                write_json(arm / "selection.json", {"epoch": epoch, "report": report})
            metrics = {"group/minimum_gate_ratio": report["selected"]["minimum_gate_ratio"],
                       "group/macro_balanced_accuracy": report["selected"]["macro_balanced_accuracy"]}
            for source, result in report["selected"]["groups"].items():
                for key in ("sensitivity", "specificity"):
                    metrics[f"{source}/{key}"] = result["operating_point"][key]
                metrics[f"{source}/mAP50_95"] = result["detection"]["mAP50_95"]
            fitness = report["selected"]["minimum_gate_ratio"]
            if self.best_fitness is None or fitness > self.best_fitness:
                self.best_fitness = fitness
            return metrics, fitness

        def final_eval(self):
            # Native best.pt is a recovery artifact. Selection is the exact
            # evaluated snapshot in selection.json, not pooled/default fitness.
            if self.selected_report is None:
                raise RuntimeError("no complete grouped validation checkpoint")
            shutil.copy2(self.selected_path, arm / "checkpoints/selected.pt")
            write_json(arm / "progress.json", {"stage": "completed", "epochs": protocol["epochs"], "updated_at": utc()})

        def plot_metrics(self):
            # Stock plotting recognizes only column names containing 'metrics'.
            # Plot the actual per-group series and losses without pooled aliases.
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            import math
            with self.csv.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            if not rows:
                return
            columns = [key for key in rows[0] if key not in {"epoch", "time"} and not key.startswith("lr/")]
            figure, axes = plt.subplots(math.ceil(len(columns) / 3), 3, figsize=(13, 3 * math.ceil(len(columns) / 3)), squeeze=False)
            for axis, key in zip(axes.flat, columns):
                axis.plot([float(row["epoch"]) for row in rows], [float(row[key]) for row in rows], marker="o")
                axis.set(title=key, xlabel="Sampled epoch")
            for axis in list(axes.flat)[len(columns):]:
                axis.set_visible(False)
            figure.suptitle(f"{mode}: grouped development validation, not test performance")
            figure.tight_layout()
            figure.savefig(arm / "figures/grouped_epoch_metrics.png", dpi=150)
            plt.close(figure)

    parameters = dict(model=protocol["base_weights"], data=str(experiment / "config/data.yaml"),
                      epochs=protocol["epochs"], imgsz=protocol["imgsz"], batch=protocol["batch"],
                      device=protocol["device"], workers=0, optimizer="AdamW", lr0=protocol["learning_rate"],
                      lrf=0.1, cos_lr=True, warmup_epochs=0.5, warmup_bias_lr=0.0, weight_decay=0.0005,
                      box=9.0, cls=0.3, dfl=1.5, hsv_h=0.0, hsv_s=0.0, hsv_v=0.12,
                      degrees=7.0, translate=0.08, scale=0.25, shear=0.0, perspective=0.0,
                      fliplr=0.5, flipud=0.0, mosaic=0.0, mixup=0.0, close_mosaic=0,
                      amp=True, cache=False, rect=False, multi_scale=0.0, compile=False,
                      fraction=1.0, patience=0, seed=protocol["seed"], deterministic=True,
                      project=str(arm), name="trainer", exist_ok=True, save_period=1, plots=True, val=True)
    write_json(arm / "config/training_parameters.json", parameters)
    try:
        trainer = PilotTrainer(overrides=parameters)
        trainer.train()
        if file_sha256(arm / "checkpoints/selected.pt") != trainer.selected_report["weights_sha256"]:
            raise ValueError("selected checkpoint hash differs from evaluated weights")
        finish_run_manifest(arm, manifest, status="completed", organize=True)
    except BaseException as error:
        manifest["traceback"] = traceback.format_exc()
        finish_run_manifest(arm, manifest, status="failed", error=str(error))
        raise


def compare(experiment: Path, protocol: dict):
    baseline = json.loads((experiment / "baseline/evaluation/grouped_validation.json").read_text(encoding="utf-8"))
    reports = {"v9_baseline": baseline}
    for mode in protocol["arms"]:
        reports[mode] = json.loads((experiment / f"arms/{mode}/selection.json").read_text(encoding="utf-8"))["report"]
    best = max(reports, key=lambda name: selection_key(reports[name]))
    summary = {"status": "engineering_smoke_only" if protocol["smoke_only"] else "completed_development_pilot",
               "completed_at": utc(), "preferred_development_checkpoint": best, "reports": reports,
               "any_all_group_validation_pass": any(row["selected"]["all_gates_passed"] for row in reports.values()) if not protocol["smoke_only"] else None,
               "independent_test_required": True, "model_promoted": False, "test_data_opened": False}
    write_json(experiment / "metrics/comparison.json", summary)
    lines = ["# Anatomy v10 paired pilot", "", f"Status: {summary['status']}", "",
             "Validation only; no independent test or clinical approval. All arms start from the same v9 checkpoint.", "",
             "| Candidate | Global threshold | Worst metric/gate ratio | Frac sensitivity | Frac specificity | GRAZ sensitivity | GRAZ specificity | All validation gates |",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for name, report in reports.items():
        selected = report["selected"]
        a, b = [selected["groups"][source]["operating_point"] for source in SOURCES]
        lines.append(f"| {name} | {selected['threshold']:.2f} | {selected['minimum_gate_ratio']:.4f} | {a['sensitivity']:.4f} | {a['specificity']:.4f} | {b['sensitivity']:.4f} | {b['specificity']:.4f} | {selected['all_gates_passed']} |")
    lines += ["", f"Preferred development checkpoint: {best}. No auto-expansion or promotion.", "",
              "Diagnostic review CSVs contain validation cases only. They are not training manifests; do not import them into training.", "",
              "Single seed, short sampled epochs, reused development validation and prior test exposure limit inference. New independent evaluation is required.", ""]
    (experiment / "PILOT_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(11, 4))
    for axis, source in zip(axes, SOURCES):
        for metric, marker in (("sensitivity", "o"), ("specificity", "s")):
            axis.plot(list(reports), [row["selected"]["groups"][source]["operating_point"][metric] for row in reports.values()], marker=marker, label=metric)
            axis.axhline(GATES[source][metric], linestyle="--", alpha=0.5, label=f"{metric} gate")
        axis.set(title=source, ylim=(0, 1.05), ylabel="Validation image-level metric")
        axis.legend(fontsize=8)
    figure.suptitle("Engineering smoke only" if protocol["smoke_only"] else "Development validation — no independent test")
    figure.tight_layout()
    figure.savefig(experiment / "figures/grouped_validation_comparison.png", dpi=150)
    plt.close(figure)
    write_json(experiment / "progress.json", {"stage": "completed", "updated_at": utc(), "preferred": best})
    print(json.dumps({"completed_experiment": str(experiment), "preferred": best}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("pilot", "baseline", "arm", "compare"), default="pilot")
    parser.add_argument("--experiment", type=Path)
    parser.add_argument("--arm", choices=("natural", "balanced"))
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    experiment = args.experiment
    try:
        if args.phase == "pilot":
            if experiment:
                raise ValueError("pilot always creates a fresh non-overwriting experiment")
            experiment = prepare(args.smoke)
            protocol, _ = load_protocol(experiment)
            for stage, arm in (("baseline", None), ("arm", "natural"), ("arm", "balanced"), ("compare", None)):
                name = arm or stage
                write_json(experiment / "progress.json", {"stage": name, "updated_at": utc()})
                command = [sys.executable, "-u", str(Path(__file__).resolve()), "--phase", stage, "--experiment", str(experiment)]
                if arm:
                    command += ["--arm", arm]
                with (experiment / f"logs/{name}.stdout.log").open("x", encoding="utf-8") as stdout, (experiment / f"logs/{name}.stderr.log").open("x", encoding="utf-8") as stderr:
                    subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr, check=True)
            return
        if experiment is None:
            raise ValueError("a governed experiment is required")
        protocol, index = load_protocol(experiment)
        resource_guard()
        if args.phase == "baseline":
            evaluate_groups(Path(protocol["base_weights"]), experiment / "baseline/evaluation", protocol, index)
        elif args.phase == "arm":
            if args.arm is None:
                raise ValueError("arm is required")
            train_arm(experiment, args.arm, protocol, index)
        else:
            compare(experiment, protocol)
    except BaseException:
        if experiment and experiment.is_dir():
            write_json(experiment / "failure.json", {"at": utc(), "status": "technical_failure", "traceback": traceback.format_exc(),
                                                     "automatic_retry": False, "model_promoted": False})
        raise


if __name__ == "__main__":
    main()
