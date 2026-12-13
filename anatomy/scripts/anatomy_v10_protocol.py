"""Pure, testable rules for a validation-only Anatomy v10 development pilot."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import random
from collections import Counter, defaultdict
from pathlib import Path

from evaluate_anatomy_multisource_v9 import (
    THRESHOLDS, file_sha256, image_key, threshold_metrics, write_json,
)

SOURCES = ("fracatlas-v7", "grazpedwri-dx")
GATES = {
    SOURCES[0]: {"recall": 0.30, "mAP50_95": 0.1231, "sensitivity": 0.72, "specificity": 0.90},
    SOURCES[1]: {"recall": 0.74, "mAP50_95": 0.44, "sensitivity": 0.91, "specificity": 0.90},
}


def indexed_key(path: str | Path) -> str:
    """Lexical key for paths already resolved and checked at index construction."""
    return os.path.normcase(os.path.abspath(path))


def safe_member(root: Path, relative: str, split: str, kind: str) -> Path:
    part = Path(relative)
    if part.is_absolute() or len(part.parts) != 3 or part.parts[:2] != (split, kind):
        raise ValueError(f"unexpected {split}/{kind} membership: {relative}")
    result = (root / part).resolve()
    if not result.is_relative_to(root / split / kind):
        raise ValueError("membership escapes dataset split")
    if not result.is_file():
        raise FileNotFoundError(result)
    return result


def development_index(dataset: Path, *, verify_images: bool = True) -> tuple[list[dict], dict]:
    """Open only manifest-authorized train/valid paths; never a source test folder."""
    dataset = dataset.resolve()
    audit_path = dataset / "build_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit["graz_patient_audit"]["cross_split_patients"] != 0:
        raise ValueError("upstream patient audit failed")
    if audit["exact_content_audit"].get("status") != "passed" or audit["exact_content_audit"]["cross_split_hashes"] != 0:
        raise ValueError("upstream content audit failed")
    if audit["test_policy"]["materialized_in_candidate"] is not False:
        raise ValueError("test images must not be materialized for development")
    records, seen, patients, hashes = [], set(), defaultdict(set), defaultdict(set)
    with (dataset / "source_manifest.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            split, source = row["source_split"], row["source"]
            if split not in {"train", "valid"} or source not in SOURCES:
                raise ValueError("only the two audited training/validation sources are allowed")
            image = safe_member(dataset, row["destination_image"], split, "images")
            label = safe_member(dataset, row["destination_label"], split, "labels")
            if image.stem != label.stem or label.suffix != ".txt" or indexed_key(image) in seen:
                raise ValueError("duplicate/mismatched image-label membership")
            seen.add(indexed_key(image))
            expected_hash = row["sha256"]
            if not isinstance(expected_hash, str) or len(expected_hash) != 64:
                raise ValueError("missing upstream image hash")
            if verify_images and file_sha256(image) != expected_hash:
                raise ValueError(f"source image changed: {image}")
            instances = 0
            label_bytes = label.read_bytes()
            for raw in label_bytes.decode("utf-8").splitlines():
                if not raw.strip():
                    continue
                values = [float(token) for token in raw.split()]
                if (len(values) != 5 or not all(math.isfinite(x) for x in values)
                        or values[0] != 0 or not all(0 <= x <= 1 for x in values[1:])
                        or values[3] <= 0 or values[4] <= 0):
                    raise ValueError(f"invalid fracture label: {label}")
                instances += 1
            if instances != row["instances"]:
                raise ValueError(f"annotation instance count changed: {label}")
            group = row["group_id"]
            if source == SOURCES[1]:
                if group is None:
                    raise ValueError("GRAZ patient ID missing")
                patients[str(group)].add(split)
            hashes[expected_hash].add(split)
            records.append({"image": str(image), "label": str(label), "source": source,
                            "split": split, "group_id": group, "instances": instances,
                            "image_sha256": expected_hash, "label_sha256": hashlib.sha256(label_bytes).hexdigest()})
            if len(records) % 2000 == 0:
                print(json.dumps({"development_audit_images": len(records)}), flush=True)
    if any(len(splits) > 1 for splits in patients.values()) or any(len(splits) > 1 for splits in hashes.values()):
        raise ValueError("development split leakage")
    counts = Counter(f"{row['source']}:{row['split']}" for row in records)
    for source in SOURCES:
        for split in ("train", "valid"):
            if counts[f"{source}:{split}"] != audit["source_counts"][f"{source}:{split}"]:
                raise ValueError("development membership count mismatch")
    records.sort(key=lambda row: indexed_key(row["image"]))
    digest = hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
    return records, {"records_sha256": digest, "source_counts": dict(counts),
                     "image_content_verified": verify_images, "audit_sha256": file_sha256(audit_path),
                     "source_manifest_sha256": file_sha256(dataset / "source_manifest.jsonl"),
                     "limitations": audit["hard_limitations"], "test_data_opened": False}


def epoch_indices(sources: list[str], mode: str, draws: int, seed: int, epoch: int) -> list[int]:
    if draws < 2 or draws % 2 or mode not in {"natural", "balanced"}:
        raise ValueError("even positive draw budget and known sampling mode required")
    groups = {name: [i for i, value in enumerate(sources) if value == name] for name in SOURCES}
    if any(not group for group in groups.values()) or set(sources) != set(SOURCES):
        raise ValueError("both and only the two audited sources are required")
    rng = random.Random(seed + epoch)

    def draw(pool, count):
        result = []
        while len(result) < count:
            shuffled = list(pool)
            rng.shuffle(shuffled)
            result.extend(shuffled[:count - len(result)])
        return result

    selected = (draw(list(range(len(sources))), draws) if mode == "natural" else
                draw(groups[SOURCES[0]], draws // 2) + draw(groups[SOURCES[1]], draws // 2))
    rng.shuffle(selected)
    return selected


class EpochSampler:
    """Sampler protocol supported by PyTorch and Ultralytics InfiniteDataLoader."""
    def __init__(self, sources, mode, draws, seed, on_epoch=None):
        self.sources, self.mode, self.draws, self.seed = sources, mode, draws, seed
        self.on_epoch, self.epoch = on_epoch, 0

    def __len__(self):
        return self.draws

    def __iter__(self):
        epoch = self.epoch
        selected = epoch_indices(self.sources, self.mode, self.draws, self.seed, epoch)
        self.epoch += 1
        if self.on_epoch is not None:
            self.on_epoch(epoch, selected, self.sources)
        return iter(selected)


def group_selection(cases: dict[str, list[dict]], detection: dict[str, dict]) -> dict:
    """One global threshold, chosen by the worst normalized criterion, never source routing."""
    if set(cases) != set(SOURCES) or set(detection) != set(SOURCES):
        raise ValueError("both groups must be evaluated")
    for group in cases.values():
        for case in group:
            for box in case["predictions"]:
                if len(box) != 5 or not all(math.isfinite(value) for value in box) or not 0 <= box[4] <= 1:
                    raise ValueError("invalid predicted box/confidence")
    sweep = []
    for threshold in THRESHOLDS:
        groups, ratios, balanced = {}, [], []
        for source in SOURCES:
            if not cases[source] or not any(row["ground_truth"] for row in cases[source]) or not any(not row["ground_truth"] for row in cases[source]):
                raise ValueError("every validation group needs positive and negative images")
            operating = threshold_metrics(cases[source], threshold, 0.5)
            values = {"recall": detection[source]["recall"], "mAP50_95": detection[source]["mAP50_95"],
                      "sensitivity": operating["sensitivity"], "specificity": operating["specificity"]}
            if not all(math.isfinite(value) and 0 <= value <= 1 for value in values.values()):
                raise ValueError("invalid group metric")
            results = {name: value >= GATES[source][name] for name, value in values.items()}
            ratios.extend(value / GATES[source][name] for name, value in values.items())
            balanced.append(operating["balanced_accuracy"])
            groups[source] = {"case_count": len(cases[source]), "detection": detection[source],
                              "operating_point": operating, "gate_results": results,
                              "all_gates_passed": all(results.values())}
        sweep.append({"threshold": threshold, "minimum_gate_ratio": min(ratios),
                      "macro_balanced_accuracy": sum(balanced) / len(balanced), "groups": groups,
                      "all_gates_passed": all(row["all_gates_passed"] for row in groups.values())})
    # Deterministic tie-breaks; no tiny scalar epsilon may change primary ordering.
    selected = max(sweep, key=lambda row: (row["minimum_gate_ratio"], row["macro_balanced_accuracy"], row["threshold"]))
    return {"role": "development_validation_only", "selected": selected, "threshold_sweep": sweep,
            "rule": "maximize minimum metric/gate ratio across all 8 criteria; tie: macro balanced accuracy, higher threshold",
            "clinical_approval": False, "independent_test_required": True}


def selection_key(report: dict) -> tuple:
    row = report["selected"]
    return row["minimum_gate_ratio"], row["macro_balanced_accuracy"], row["threshold"]


def write_review_queue(cases: dict[str, list[dict]], selection: dict, output: Path, limit: int = 30) -> None:
    """Diagnostic validation review only; this file is never a training manifest."""
    threshold = selection["selected"]["threshold"]
    rows = []
    for source in SOURCES:
        categorized = defaultdict(list)
        for case in cases[source]:
            score = max((float(box[4]) for box in case["predictions"]), default=0.0)
            positive = bool(case["ground_truth"])
            kind = "false_negative" if positive and score < threshold else "false_positive" if not positive and score >= threshold else None
            if kind:
                categorized[kind].append({"source": source, "image": case["image"], "split": "valid",
                                          "error_type": kind, "max_confidence": score,
                                          "threshold": threshold, "review_status": "unreviewed",
                                          "reviewer": "", "notes": "", "eligible_for_training": False})
        for kind, values in categorized.items():
            rows.extend(sorted(values, key=lambda row: row["max_confidence"], reverse=kind == "false_positive")[:limit])
    fields = ["source", "image", "split", "error_type", "max_confidence", "threshold", "review_status", "reviewer", "notes", "eligible_for_training"]
    with output.open("x", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
