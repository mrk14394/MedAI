"""Validate and import a completed Wrist expert-review CSV without retraining."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


ALLOWED = {
    "expert_fracture_present": {"YES", "NO", "UNCERTAIN"},
    "ai_finding_correct": {"YES", "NO", "UNCERTAIN"},
    "ai_missed_fracture": {"YES", "NO"},
    "ai_false_positive": {"YES", "NO"},
    "image_quality": {"GOOD", "ACCEPTABLE", "POOR"},
    "exclude_from_training": {"YES", "NO"},
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    source = args.review_csv.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    output = args.output.resolve() if args.output else source.parent / "feedback_import"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite feedback import: {output}")
    output.mkdir(parents=True, exist_ok=False)

    frame = pd.read_csv(source, dtype=str).fillna("")
    required = {"case_id", "filename", *ALLOWED}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    reviewed = frame[frame["expert_fracture_present"].str.strip() != ""].copy()
    errors: list[str] = []
    for column, allowed in ALLOWED.items():
        values = reviewed[column].str.strip().str.upper()
        invalid = sorted(set(values[~values.isin(allowed)]))
        if invalid:
            errors.append(f"{column}: invalid values {invalid}; allowed {sorted(allowed)}")
        reviewed[column] = values
    if errors:
        raise ValueError("; ".join(errors))

    imported = output / "validated_wrist_expert_feedback.csv"
    reviewed.to_csv(imported, index=False, encoding="utf-8-sig")
    summary = {
        "schema_version": 1,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "template_rows": len(frame),
        "reviewed_rows": len(reviewed),
        "fracture_truth_counts": reviewed["expert_fracture_present"].value_counts().to_dict(),
        "ai_correct_counts": reviewed["ai_finding_correct"].value_counts().to_dict(),
        "missed_fracture_count": int((reviewed["ai_missed_fracture"] == "YES").sum()),
        "false_positive_count": int((reviewed["ai_false_positive"] == "YES").sum()),
        "excluded_count": int((reviewed["exclude_from_training"] == "YES").sum()),
        "next_step": "Human approval is required before using feedback for labels, thresholds, training, or model promotion.",
    }
    (output / "feedback_import_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
