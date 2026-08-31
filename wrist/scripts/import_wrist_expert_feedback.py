"""Validate and import a completed Wrist expert-review CSV without retraining."""

from __future__ import annotations

import argparse
import hashlib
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


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def import_feedback(source: Path, output: Path) -> dict[str, object]:
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite feedback import: {output}")

    frame = pd.read_csv(source, dtype=str).fillna("")
    required = {"case_id", "filename", "ai_prediction_present", "ai_max_confidence_percent", *ALLOWED}
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    for identity in ("case_id", "filename"):
        values = frame[identity].str.strip()
        if (values == "").any():
            raise ValueError(f"Every row requires {identity}")
        duplicates = sorted(values[values.duplicated(keep=False)].unique())
        if duplicates:
            raise ValueError(f"Duplicate {identity} values: {duplicates[:10]}")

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

    output.mkdir(parents=True, exist_ok=False)
    imported = output / "validated_wrist_expert_feedback.csv"
    reviewed.to_csv(imported, index=False, encoding="utf-8-sig")
    summary = {
        "schema_version": 1,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "source_sha256": sha256(source),
        "template_rows": len(frame),
        "reviewed_rows": len(reviewed),
        "fracture_truth_counts": reviewed["expert_fracture_present"].value_counts().to_dict(),
        "ai_correct_counts": reviewed["ai_finding_correct"].value_counts().to_dict(),
        "missed_fracture_count": int((reviewed["ai_missed_fracture"] == "YES").sum()),
        "false_positive_count": int((reviewed["ai_false_positive"] == "YES").sum()),
        "excluded_count": int((reviewed["exclude_from_training"] == "YES").sum()),
        "status": "expert_feedback_imported" if len(reviewed) else "no_expert_feedback_completed",
        "next_step": "Human approval is required before using feedback for labels, thresholds, training, or model promotion.",
    }
    (output / "feedback_import_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    source = args.review_csv.resolve()
    output = args.output.resolve() if args.output else source.parent / "feedback_import"
    summary = import_feedback(source, output)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
