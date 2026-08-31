"""Auditable binary clinical-review metrics shared by MedAI modalities.

This module intentionally separates *expert-reviewed analysis* from model
training and threshold selection.  It never changes a model, registry entry,
or inference configuration.  The metrics are descriptive research outputs and
must not be presented as prospective clinical validation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, Sequence


@dataclass(frozen=True)
class BinaryCase:
    """One expert-reviewed case at the image/case decision level."""

    case_id: str
    truth: bool
    prediction: bool
    score: float | None = None


TRUE_VALUES = {"1", "TRUE", "T", "YES", "Y", "POSITIVE", "PRESENT"}
FALSE_VALUES = {"0", "FALSE", "F", "NO", "N", "NEGATIVE", "ABSENT"}
UNRESOLVED_VALUES = {"", "UNCERTAIN", "UNSURE", "UNKNOWN", "NOT REVIEWED", "NOT_REVIEWED", "NA", "N/A"}


def parse_binary(value: object, *, field_name: str) -> bool | None:
    """Parse a strict binary label; unresolved labels return ``None``.

    Unknown non-empty values raise instead of being silently discarded.  This
    prevents a spelling error in expert ground truth from changing metrics.
    """

    normalized = str(value if value is not None else "").strip().upper()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    if normalized in UNRESOLVED_VALUES:
        return None
    raise ValueError(f"Unrecognised {field_name} value: {value!r}")


def parse_count_prediction(value: object, *, field_name: str) -> bool:
    """Convert an AI finding count into an image-level binary prediction."""

    normalized = str(value if value is not None else "").strip()
    if normalized == "":
        raise ValueError(f"Missing {field_name}")
    try:
        number = float(normalized)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {field_name}: {value!r}") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"Invalid {field_name}: {value!r}")
    return number > 0


def parse_percent_score(value: object, *, field_name: str) -> float | None:
    """Parse a 0..100 confidence field into a 0..1 descriptive score."""

    normalized = str(value if value is not None else "").strip()
    if normalized == "":
        return None
    try:
        number = float(normalized)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {field_name}: {value!r}") from exc
    if not math.isfinite(number) or not 0 <= number <= 100:
        raise ValueError(f"{field_name} must be between 0 and 100: {value!r}")
    return number / 100.0


def safe_ratio(numerator: int | float, denominator: int | float) -> float | None:
    return float(numerator) / float(denominator) if denominator else None


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> dict[str, float] | None:
    """Wilson score interval for a binomial proportion."""

    if total <= 0:
        return None
    proportion = successes / total
    denominator = 1 + (z * z / total)
    centre = proportion + (z * z / (2 * total))
    margin = z * math.sqrt((proportion * (1 - proportion) + z * z / (4 * total)) / total)
    return {
        "low": max(0.0, (centre - margin) / denominator),
        "high": min(1.0, (centre + margin) / denominator),
    }


def roc_auc(cases: Sequence[BinaryCase]) -> float | None:
    """Tie-aware ROC AUC using the Mann-Whitney rank statistic."""

    scored = [case for case in cases if case.score is not None]
    positives = sum(case.truth for case in scored)
    negatives = len(scored) - positives
    if not positives or not negatives:
        return None
    ordered = sorted(scored, key=lambda case: float(case.score))
    positive_rank_sum = 0.0
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end].score == ordered[index].score:
            end += 1
        average_rank = ((index + 1) + end) / 2.0
        positive_rank_sum += average_rank * sum(case.truth for case in ordered[index:end])
        index = end
    return (positive_rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def average_precision(cases: Sequence[BinaryCase]) -> float | None:
    """Threshold-grouped average precision (area under stepwise PR curve)."""

    scored = [case for case in cases if case.score is not None]
    positives = sum(case.truth for case in scored)
    negatives = len(scored) - positives
    if not positives or not negatives:
        return None
    ordered = sorted(scored, key=lambda case: float(case.score), reverse=True)
    true_positives = false_positives = 0
    prior_recall = area = 0.0
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end].score == ordered[index].score:
            end += 1
        group = ordered[index:end]
        true_positives += sum(case.truth for case in group)
        false_positives += sum(not case.truth for case in group)
        recall = true_positives / positives
        precision = true_positives / (true_positives + false_positives)
        area += (recall - prior_recall) * precision
        prior_recall = recall
        index = end
    return area


def _metric_intervals(tp: int, fp: int, tn: int, fn: int) -> dict[str, dict[str, float] | None]:
    return {
        "sensitivity": wilson_interval(tp, tp + fn),
        "specificity": wilson_interval(tn, tn + fp),
        "precision": wilson_interval(tp, tp + fp),
        "negative_predictive_value": wilson_interval(tn, tn + fn),
        "accuracy": wilson_interval(tp + tn, tp + fp + tn + fn),
    }


def compute_binary_metrics(
    cases: Iterable[BinaryCase],
    *,
    positive_label: str,
    source_accounting: dict[str, object] | None = None,
) -> dict[str, object]:
    """Compute image/case-level metrics with honest undefined values."""

    case_list = list(cases)
    ids = [case.case_id for case in case_list]
    if any(not case_id.strip() for case_id in ids):
        raise ValueError("Every included case requires a non-empty case_id")
    duplicates = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
    if duplicates:
        raise ValueError(f"Duplicate included case_id values: {duplicates[:10]}")
    for case in case_list:
        if case.score is not None and (not math.isfinite(case.score) or not 0 <= case.score <= 1):
            raise ValueError(f"Score for {case.case_id!r} must be between 0 and 1")

    tp = sum(case.truth and case.prediction for case in case_list)
    fp = sum((not case.truth) and case.prediction for case in case_list)
    tn = sum((not case.truth) and (not case.prediction) for case in case_list)
    fn = sum(case.truth and (not case.prediction) for case in case_list)
    sensitivity = safe_ratio(tp, tp + fn)
    specificity = safe_ratio(tn, tn + fp)
    precision = safe_ratio(tp, tp + fp)
    npv = safe_ratio(tn, tn + fn)
    accuracy = safe_ratio(tp + tn, len(case_list))
    f1 = safe_ratio(2 * tp, 2 * tp + fp + fn)
    balanced = None if sensitivity is None or specificity is None else (sensitivity + specificity) / 2.0
    scores_present = sum(case.score is not None for case in case_list)
    class_count = len({case.truth for case in case_list})

    if not case_list:
        status = "insufficient_expert_ground_truth"
    elif class_count < 2:
        status = "limited_single_class_ground_truth"
    else:
        status = "expert_review_metrics_available"

    accounting = dict(source_accounting or {})
    accounting["included_rows"] = len(case_list)
    accounting["scored_rows"] = scores_present
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "unit_of_analysis": "case_or_image_level",
        "positive_label": positive_label,
        "case_accounting": accounting,
        "confusion_matrix": {"true_positive": tp, "false_positive": fp, "true_negative": tn, "false_negative": fn},
        "metrics": {
            "sensitivity": sensitivity,
            "specificity": specificity,
            "precision": precision,
            "negative_predictive_value": npv,
            "false_negative_rate": None if sensitivity is None else 1.0 - sensitivity,
            "false_positive_rate": None if specificity is None else 1.0 - specificity,
            "accuracy": accuracy,
            "balanced_accuracy": balanced,
            "f1_score": f1,
            "roc_auc": roc_auc(case_list) if scores_present == len(case_list) else None,
            "average_precision": average_precision(case_list) if scores_present == len(case_list) else None,
        },
        "confidence_intervals_95": _metric_intervals(tp, fp, tn, fn),
        "score_interpretation": "AI confidence is an uncalibrated descriptive score unless separately validated.",
        "disclaimer": "Retrospective expert-review analysis only; not prospective clinical validation and not a standalone diagnosis.",
    }
