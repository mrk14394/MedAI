"""Validate and import Anatomy expert feedback without changing the model."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ALLOWED = {
    "expert_fracture_present": {"YES", "NO", "UNCERTAIN"},
    "ai_finding_correct": {"YES", "NO", "UNCERTAIN"},
    "ai_missed_fracture": {"YES", "NO"},
    "ai_false_positive": {"YES", "NO"},
    "image_quality": {"GOOD", "ACCEPTABLE", "POOR"},
    "exclude_from_analysis": {"YES", "NO"},
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def import_feedback(source: Path, output: Path) -> dict[str, object]:
    source = source.resolve()
    output = output.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite feedback import: {output}")
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        columns = set(reader.fieldnames or [])
    required = {"case_id", "filename", "ai_prediction_present", "ai_max_confidence_percent", *ALLOWED}
    missing = sorted(required - columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    identities: set[str] = set()
    reviewed: list[dict[str, str]] = []
    for index, row in enumerate(rows, 1):
        case_id = row["case_id"].strip()
        filename = row["filename"].strip()
        if not case_id or not filename:
            raise ValueError(f"Row {index} requires case_id and filename")
        if case_id in identities:
            raise ValueError(f"Duplicate case_id: {case_id}")
        identities.add(case_id)
        if not row["expert_fracture_present"].strip():
            continue
        normalized = dict(row)
        for field, allowed in ALLOWED.items():
            value = row[field].strip().upper()
            if value not in allowed:
                raise ValueError(f"Row {index} {field}: {value!r}; allowed {sorted(allowed)}")
            normalized[field] = value
        reviewed.append(normalized)
    output.mkdir(parents=True, exist_ok=False)
    imported = output / "validated_anatomy_expert_feedback.csv"
    with imported.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(reader.fieldnames or []))
        writer.writeheader()
        writer.writerows(reviewed)
    summary = {
        "schema_version": 1,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "source_sha256": sha256(source),
        "template_rows": len(rows),
        "reviewed_rows": len(reviewed),
        "fracture_truth_counts": dict(Counter(row["expert_fracture_present"] for row in reviewed)),
        "missed_fracture_count": sum(row["ai_missed_fracture"] == "YES" for row in reviewed),
        "false_positive_count": sum(row["ai_false_positive"] == "YES" for row in reviewed),
        "excluded_count": sum(row["exclude_from_analysis"] == "YES" for row in reviewed),
        "status": "expert_feedback_imported" if reviewed else "no_expert_feedback_completed",
        "next_step": "Human approval is required before labels, thresholds, training, or registry promotion change.",
    }
    (output / "feedback_import_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-csv", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.review_csv.parent / "feedback_import"
    print(json.dumps(import_feedback(args.review_csv, output), indent=2))


if __name__ == "__main__":
    main()
