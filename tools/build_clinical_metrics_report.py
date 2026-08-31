"""Build a versioned clinical-review metrics report for Brain or Wrist."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.clinical_metrics import (  # noqa: E402
    BinaryCase,
    compute_binary_metrics,
    parse_binary,
    parse_count_prediction,
    parse_percent_score,
)


SCHEMAS = {
    "brain": {
        "truth": "expert_tumor_present_yes_no_uncertain",
        "prediction": "ai_finding_count",
        "prediction_kind": "count",
        "score": "ai_confidence_percent",
        "positive_label": "expert_tumor_present",
        "exclude": None,
    },
    "wrist": {
        "truth": "expert_fracture_present",
        "prediction": "ai_prediction_present",
        "prediction_kind": "binary",
        "prediction_fallback": "ai_finding_count",
        "score": "ai_max_confidence_percent",
        "positive_label": "expert_fracture_present",
        "exclude": "exclude_from_training",
    },
    "anatomy": {
        "truth": "expert_fracture_present",
        "prediction": "ai_prediction_present",
        "prediction_kind": "binary",
        "prediction_fallback": "ai_finding_count",
        "score": "ai_max_confidence_percent",
        "positive_label": "expert_fracture_present",
        "exclude": "exclude_from_analysis",
    },
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _case_id(row: dict[str, str], index: int) -> str:
    return (row.get("case_id") or row.get("filename") or f"row-{index}").strip()


def load_cases(modality: str, csv_path: Path) -> tuple[list[BinaryCase], dict[str, object]]:
    schema = SCHEMAS[modality]
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        columns = set(reader.fieldnames or [])
    required = {schema["truth"], schema["prediction"]}
    if schema.get("prediction_fallback"):
        required.discard(schema["prediction"])
        if schema["prediction"] not in columns and schema["prediction_fallback"] not in columns:
            required.add(f"{schema['prediction']} or {schema['prediction_fallback']}")
    missing = sorted(column for column in required if column not in columns)
    if missing:
        raise ValueError(f"Missing required columns for {modality}: {missing}")

    cases: list[BinaryCase] = []
    excluded = {"not_reviewed_or_uncertain": 0, "expert_excluded": 0}
    for index, row in enumerate(rows, 1):
        truth = parse_binary(row.get(schema["truth"], ""), field_name=schema["truth"])
        if truth is None:
            excluded["not_reviewed_or_uncertain"] += 1
            continue
        exclude_field = schema.get("exclude")
        if exclude_field and exclude_field in columns:
            exclude = parse_binary(row.get(exclude_field, ""), field_name=exclude_field)
            if exclude is True:
                excluded["expert_excluded"] += 1
                continue

        prediction_value = row.get(schema["prediction"], "")
        if schema["prediction_kind"] == "binary" and str(prediction_value).strip() != "":
            prediction = parse_binary(prediction_value, field_name=schema["prediction"])
            if prediction is None:
                raise ValueError(f"AI prediction cannot be uncertain at row {index}")
        else:
            prediction_field = schema.get("prediction_fallback", schema["prediction"])
            prediction = parse_count_prediction(row.get(prediction_field, ""), field_name=prediction_field)
        score_field = schema["score"]
        score = parse_percent_score(row.get(score_field, ""), field_name=score_field) if score_field in columns else None
        cases.append(BinaryCase(_case_id(row, index), truth, prediction, score))

    accounting = {
        "input_rows": len(rows),
        "excluded_rows": sum(excluded.values()),
        "exclusion_counts": excluded,
    }
    return cases, accounting


def markdown_report(modality: str, source: Path, report: dict[str, object]) -> str:
    metrics = report["metrics"]
    matrix = report["confusion_matrix"]
    accounting = report["case_accounting"]

    def shown(value: object) -> str:
        return "not estimable" if value is None else f"{float(value):.4f}"

    return f"""# MedAI {modality.title()} Expert-review Metrics

**Status:** `{report['status']}`
**Source:** `{source}`
**Included / input rows:** {accounting['included_rows']} / {accounting['input_rows']}

## Confusion matrix

| | Expert positive | Expert negative |
|---|---:|---:|
| AI finding | {matrix['true_positive']} | {matrix['false_positive']} |
| No AI finding | {matrix['false_negative']} | {matrix['true_negative']} |

## Metrics

| Metric | Value |
|---|---:|
| Sensitivity | {shown(metrics['sensitivity'])} |
| Specificity | {shown(metrics['specificity'])} |
| Precision | {shown(metrics['precision'])} |
| Negative predictive value | {shown(metrics['negative_predictive_value'])} |
| False-negative rate | {shown(metrics['false_negative_rate'])} |
| False-positive rate | {shown(metrics['false_positive_rate'])} |
| Accuracy | {shown(metrics['accuracy'])} |
| Balanced accuracy | {shown(metrics['balanced_accuracy'])} |
| F1 score | {shown(metrics['f1_score'])} |
| ROC-AUC | {shown(metrics['roc_auc'])} |
| Average precision | {shown(metrics['average_precision'])} |

## Interpretation boundary

{report['disclaimer']}

AI confidence is treated as an uncalibrated descriptive score. Undefined
metrics remain `not estimable`; they are never replaced by zero.
"""


def default_output(modality: str) -> Path:
    return ROOT / modality / "validation" / "clinical_metrics" / datetime.now().strftime("%Y%m%d_%H%M%S")


def build_report(modality: str, input_csv: Path, output_dir: Path) -> tuple[Path, Path]:
    source = input_csv.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite clinical metrics output: {output_dir}")
    cases, accounting = load_cases(modality, source)
    report = compute_binary_metrics(cases, positive_label=SCHEMAS[modality]["positive_label"], source_accounting=accounting)
    report["modality"] = modality
    report["source_csv"] = str(source)
    report["source_sha256"] = sha256(source)
    output_dir.mkdir(parents=True, exist_ok=False)
    json_path = output_dir / "clinical_metrics.json"
    md_path = output_dir / "clinical_metrics.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(markdown_report(modality, source, report), encoding="utf-8")
    return json_path, md_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modality", choices=sorted(SCHEMAS), required=True)
    parser.add_argument("--input", type=Path, required=True, help="Completed expert-review CSV")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve() if args.output else default_output(args.modality)
    json_path, md_path = build_report(args.modality, args.input, output)
    print(f"Clinical metrics JSON: {json_path}")
    print(f"Clinical metrics report: {md_path}")
    print("Retrospective expert-review analysis only; not prospective clinical validation.")


if __name__ == "__main__":
    main()
