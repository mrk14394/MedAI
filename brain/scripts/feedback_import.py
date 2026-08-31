"""Stage 3.4 — Import filled clinical_review_template.csv and split by expert outcome.

Usage:
    python feedback_import.py
    python feedback_import.py --input path/to/filled_template.csv

Outputs to: validation/feedback_import/<timestamp>/
    accepted.csv / rejected.csv / uncertain.csv / not_reviewed.csv
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT  = SCRIPT_DIR.parent

DEFAULT_INPUT  = BRAIN_ROOT / "validation" / "clinical_review_pack" / "clinical_review_template.csv"
OUTPUT_ROOT    = BRAIN_ROOT / "validation" / "feedback_import"
OUTCOME_COL    = "expert_review_outcome_accept_reject_uncertain"

OUTCOME_MAP = {
    "accept": "accepted", "accepted": "accepted",
    "reject": "rejected", "rejected": "rejected",
    "uncertain": "uncertain", "unsure": "uncertain",
}
TRUTH_COL = "expert_tumor_present_yes_no_uncertain"
ALLOWED_TRUTH = {"YES", "NO", "UNCERTAIN"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def import_feedback(csv_path: Path, out_dir: Path) -> dict[str, object]:
    import pandas as pd

    source = csv_path.resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if out_dir.exists():
        raise FileExistsError(f"Refusing to overwrite feedback import: {out_dir}")

    df = pd.read_csv(source, dtype=str, keep_default_na=False)
    required = {"filename", OUTCOME_COL, TRUTH_COL}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    filenames = df["filename"].str.strip()
    if (filenames == "").any():
        raise ValueError("Every feedback row requires a filename")
    duplicates = sorted(filenames[filenames.duplicated(keep=False)].unique())
    if duplicates:
        raise ValueError(f"Duplicate filename values: {duplicates[:10]}")

    raw_outcome = df[OUTCOME_COL].str.strip().str.lower()
    normalized_outcome = raw_outcome.map(OUTCOME_MAP)
    invalid_outcomes = sorted(raw_outcome[(raw_outcome != "") & normalized_outcome.isna()].unique())
    if invalid_outcomes:
        raise ValueError(f"Invalid {OUTCOME_COL} values: {invalid_outcomes}")
    df["_outcome"] = normalized_outcome.fillna("not_reviewed")

    reviewed = df["_outcome"] != "not_reviewed"
    truth = df[TRUTH_COL].str.strip().str.upper()
    invalid_truth = sorted(truth[reviewed & ~truth.isin(ALLOWED_TRUTH)].unique())
    if invalid_truth:
        raise ValueError(f"Reviewed rows contain invalid {TRUTH_COL} values: {invalid_truth}")
    df.loc[reviewed, TRUTH_COL] = truth[reviewed]

    out_dir.mkdir(parents=True, exist_ok=False)
    buckets = ["accepted", "rejected", "uncertain", "not_reviewed"]
    counts: dict[str, int] = {}
    for bucket in buckets:
        subset = df[df["_outcome"] == bucket].drop(columns=["_outcome"])
        subset.to_csv(out_dir / f"{bucket}.csv", index=False, encoding="utf-8-sig")
        counts[bucket] = len(subset)
    summary = {
        "schema_version": 1,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "source": str(source),
        "source_sha256": sha256(source),
        "template_rows": len(df),
        "reviewed_rows": int(reviewed.sum()),
        "bucket_counts": counts,
        "status": "expert_feedback_imported" if reviewed.any() else "no_expert_feedback_completed",
        "next_step": "Run clinical metrics only after qualified-reviewer ground truth is complete; importing does not change models or thresholds.",
        "disclaimer": "AI-assisted research workflow only; not a standalone diagnosis.",
    }
    (out_dir / "feedback_import_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(DEFAULT_INPUT))
    parser.add_argument("--output", default="")
    args = parser.parse_args()
    csv_path = Path(args.input)
    out_dir = Path(args.output).resolve() if args.output else OUTPUT_ROOT / datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        summary = import_feedback(csv_path, out_dir)
    except (FileNotFoundError, FileExistsError, ValueError) as exc:
        sys.exit(f"[ERROR] {exc}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
