"""Generate case-level engineering QA for an Anatomy experimental session."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


REPORT_NAME = "image_summary.csv"


def as_bool(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def as_float(value: object) -> float:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return 0.0


def classify(row: dict[str, str]) -> tuple[str, int, str]:
    if row.get("processing_status") != "OK":
        return "PROCESSING_ERROR", 1, "Technical processing failed; inspect the run log."
    if as_bool(row.get("input_guard_flagged")):
        return "INPUT_REVIEW", 1, "Technical input guard flagged the image."
    if as_bool(row.get("prediction_present")):
        confidence = as_float(row.get("max_confidence_percent"))
        if confidence < 20.0:
            return "LOW_CONFIDENCE_FINDING_REVIEW", 1, "Low-confidence experimental finding requires expert review."
        return "FINDING_REVIEW", 2, "Experimental finding requires expert localization review."
    return "NO_FINDING_HIGH_PRIORITY_REVIEW", 1, "Candidate sensitivity is limited; no finding cannot exclude fracture."


def run_qa(session: Path) -> tuple[Path, Path]:
    session = session.resolve()
    report = session / REPORT_NAME
    if not report.is_file():
        raise FileNotFoundError(report)
    with report.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("Anatomy image summary contains no cases")
    output = session / "qa"
    output.mkdir(parents=True, exist_ok=True)
    qa_rows: list[dict[str, object]] = []
    for row in rows:
        bucket, priority, reason = classify(row)
        qa_rows.append(
            {
                **row,
                "qa_bucket": bucket,
                "qa_priority": priority,
                "qa_reason": reason,
                "clinical_readiness": "EXPERT_REVIEW_REQUIRED",
            }
        )
    fields = list(qa_rows[0])
    csv_path = output / "anatomy_qa_report.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(qa_rows)
    counts = Counter(str(row["qa_bucket"]) for row in qa_rows)
    summary = {
        "schema_version": 1,
        "case_count": len(qa_rows),
        "bucket_counts": dict(counts),
        "all_cases_require_human_review": True,
        "model_lifecycle": "experimental_candidate_only",
        "disclaimer": "Engineering QA only; not diagnostic validation.",
    }
    json_path = output / "anatomy_qa_summary.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return csv_path, json_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True)
    args = parser.parse_args()
    report, summary = run_qa(args.session)
    print(f"Anatomy QA report: {report}")
    print(f"Anatomy QA summary: {summary}")


if __name__ == "__main__":
    main()
