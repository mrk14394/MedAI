"""Train-only source x fracture-status sampling for the V10-started v11 pilot."""
from __future__ import annotations

import math
import random
from collections import Counter

from anatomy_v10_protocol import SOURCES, epoch_indices as natural_indices, indexed_key

STRATA = tuple(f"{source}:{label}" for source in SOURCES for label in ("negative", "positive"))


def stratum(row: dict) -> str:
    if row.get("split") != "train" or row.get("source") not in SOURCES:
        raise ValueError("sampling accepts only the two audited training sources")
    instances = row.get("instances")
    if type(instances) is not int or instances < 0:
        raise ValueError("instances must be a nonnegative integer")
    return f"{row['source']}:{'positive' if instances else 'negative'}"


def validate_training_rows(rows: list[dict]) -> list[str]:
    keys = [indexed_key(row["image"]) for row in rows]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate training membership")
    labels = [stratum(row) for row in rows]
    if set(labels) != set(STRATA):
        raise ValueError("all four source/label strata must be present")
    return labels


def epoch_indices(rows: list[dict], mode: str, draws: int, seed: int, epoch: int) -> list[int]:
    if type(draws) is not int or draws < 4 or draws % 4:
        raise ValueError("draw budget must be a positive multiple of four")
    if type(epoch) is not int or epoch < 0 or type(seed) is not int:
        raise ValueError("integer seed and nonnegative epoch required")
    labels = validate_training_rows(rows)
    if mode == "natural":
        return natural_indices([row["source"] for row in rows], mode, draws, seed, epoch)
    if mode != "source_label":
        raise ValueError("unknown sampling mode")
    rng = random.Random(seed + epoch)
    selected = []
    for label in STRATA:
        pool = [i for i, value in enumerate(labels) if value == label]
        target = draws // 4
        drawn = []
        while len(drawn) < target:
            shuffled = list(pool)
            rng.shuffle(shuffled)
            drawn.extend(shuffled[:target - len(drawn)])
        selected.extend(drawn)
    rng.shuffle(selected)
    return selected


def sampling_summary(rows: list[dict], indices: list[int]) -> dict:
    labels = validate_training_rows(rows)
    if any(type(i) is not int or not 0 <= i < len(rows) for i in indices):
        raise ValueError("sample index outside training membership")
    repeats = Counter(indices)
    return {
        "draws": len(indices), "unique_indices": len(repeats),
        "maximum_repeats_per_image": max(repeats.values(), default=0),
        "source_counts": dict(Counter(rows[i]["source"] for i in indices)),
        "stratum_counts": dict(Counter(labels[i] for i in indices)),
        "unique_images_per_stratum": {label: sum(labels[i] == label for i in repeats) for label in STRATA},
    }


def assert_observed(planned: list[int], observed: list[int], rows: list[dict], mode: str, draws: int) -> dict:
    if len(planned) != draws or observed != planned:
        raise ValueError("actual image sequence differs from the frozen sampler schedule")
    summary = sampling_summary(rows, observed)
    if mode == "source_label":
        if any(summary["stratum_counts"].get(label) != draws // 4 for label in STRATA):
            raise ValueError("actual source/label quotas differ from protocol")
        for label in STRATA:
            size = sum(stratum(row) == label for row in rows)
            maximum = math.ceil((draws // 4) / size)
            repeats = Counter(i for i in observed if stratum(rows[i]) == label)
            if max(repeats.values()) > maximum:
                raise ValueError("excessive within-stratum repetition")
    elif mode != "natural":
        raise ValueError("unknown sampling mode")
    return summary


class EpochSampler:
    """The actual consumed order is checked independently at each epoch end."""
    def __init__(self, rows, mode, draws, seed, on_epoch=None):
        validate_training_rows(rows)
        self.rows, self.mode, self.draws, self.seed = rows, mode, draws, seed
        self.on_epoch, self.epoch = on_epoch, 0

    def __len__(self):
        return self.draws

    def __iter__(self):
        epoch = self.epoch
        selected = epoch_indices(self.rows, self.mode, self.draws, self.seed, epoch)
        self.epoch += 1
        if self.on_epoch is not None:
            self.on_epoch(epoch, selected, self.rows)
        return iter(selected)
