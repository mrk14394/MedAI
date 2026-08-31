"""Test check report for MedAI brain localization outputs.

Purpose:
    This script performs non-clinical test checks on a generated brain
    assistant session. It does not judge whether a patient has disease.

Inputs:
    - A brain assistant session folder containing Brain_Tumor_Local_Report_Upgraded.xlsx

Outputs:
    - test_check/test_check_report.csv
    - test_check/test_check_summary.json

Use this before clinician review to find obvious model/UX issues:
    - too many boxes
    - low-confidence clutter
    - unstable attention
    - weak confidence/stability combination
    - cases that should be prioritized for expert review
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


BRAIN_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCAN_HISTORY = BRAIN_ROOT / "outputs" / "brain_results_upgraded" / "scan_history"
REPORT_NAME = "Brain_Tumor_Local_Report_Upgraded.xlsx"


@dataclass(frozen=True)
class TestRuleSet:
    """Simple, editable thresholds for non-clinical test check."""

    high_confidence_percent: float = 80.0
    acceptable_confidence_percent: float = 60.0
    low_confidence_percent: float = 40.0
    high_stability_score: float = 0.80
    acceptable_stability_score: float = 0.65
    unstable_stability_score: float = 0.55
    max_clean_findings: int = 1
    max_review_findings: int = 2


def find_latest_session(scan_history_root: Path) -> Path:
    """Return the newest timestamped scan session that has a report file."""
    candidates = [path for path in scan_history_root.rglob(REPORT_NAME) if path.is_file()]
    if not candidates:
        raise FileNotFoundError(f"No {REPORT_NAME} found under {scan_history_root}")
    return max(candidates, key=lambda path: path.stat().st_mtime).parent


def as_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def add_reason(reasons: list[str], condition: bool, text: str) -> None:
    if condition:
        reasons.append(text)


def moa_bucket(max_confidence: float, stability_score: float, finding_count: int) -> str:
    """Human-friendly rifle MOA analogy for test quality, not clinical truth."""
    if max_confidence >= 80 and stability_score >= 0.80 and finding_count <= 1:
        return "1-2 MOA equivalent: tight model behavior"
    if max_confidence >= 60 and stability_score >= 0.65 and finding_count <= 2:
        return "2-3 MOA equivalent: usable, needs review"
    if max_confidence >= 20 and stability_score >= 0.55 and finding_count <= 4:
        return "4-6 MOA equivalent: noisy, tune before trusting"
    return ">6 MOA equivalent: unstable/off-target risk"




def clinical_readiness_label(qa_bucket: str) -> str:
    """Doctor-friendly wording for sharing test results outside the engineering team."""
    labels = {
        "TEST_PASS": "Ready for clinician review",
        "TEST_REVIEW": "Clinician review advised; technically usable",
        "TEST_TUNE_REQUIRED": "Technical tuning recommended before clinical review",
        "TEST_NO_FINDING_CHECK": "No AI-assisted finding; image/context review advised",
    }
    return labels.get(qa_bucket, "Human review required")


def clinical_priority_label(qa_bucket: str, stability_score: float, finding_count: int) -> str:
    """Simple triage wording that avoids diagnosis and stays review-oriented."""
    if qa_bucket == "TEST_PASS":
        return "Standard review priority"
    if qa_bucket == "TEST_REVIEW":
        return "Review priority"
    if stability_score < 0.55:
        return "Technical review priority: unstable attention"
    if finding_count > 2:
        return "Technical review priority: multiple detections"
    if qa_bucket == "TEST_NO_FINDING_CHECK":
        return "Context review priority"
    return "Technical review priority"


def grade_case(row: pd.Series, rules: TestRuleSet) -> dict:
    filename = str(row.get("filename", ""))
    prediction_present = as_bool(row.get("prediction_present", False))
    max_confidence = float(row.get("max_confidence_percent", 0.0) or 0.0)
    finding_count = int(row.get("finding_count", 0) or 0)
    stability_score = float(row.get("attention_stability_score", 0.0) or 0.0)
    stability_label = str(row.get("attention_stability_label", "UNKNOWN"))
    compactness = float(row.get("attention_compactness_score", 0.0) or 0.0)
    entropy = float(row.get("attention_entropy_score", 0.0) or 0.0)

    reasons: list[str] = []
    add_reason(reasons, not prediction_present, "no AI-assisted finding generated")
    add_reason(reasons, finding_count > rules.max_review_findings, "multiple detections may indicate clutter or duplicate boxes")
    add_reason(reasons, max_confidence < rules.low_confidence_percent and prediction_present, "low confidence finding")
    add_reason(reasons, stability_score < rules.unstable_stability_score, "attention unstable")
    add_reason(reasons, stability_label.upper() == "ATTENTION UNSTABLE", "attention explicitly marked unstable")
    add_reason(reasons, entropy > 0.55, "attention spread is high")
    add_reason(reasons, compactness < 0.45 and prediction_present, "attention compactness is low")

    if not prediction_present:
        qa_bucket = "TEST_NO_FINDING_CHECK"
        next_action = "Spot-check image quality and keep for expert review if clinically suspicious."
    elif not reasons and max_confidence >= rules.high_confidence_percent and stability_score >= rules.high_stability_score and finding_count <= rules.max_clean_findings:
        qa_bucket = "TEST_PASS"
        next_action = "Keep in candidate clean set; still requires clinician review before clinical use."
    elif max_confidence >= rules.acceptable_confidence_percent and stability_score >= rules.acceptable_stability_score and finding_count <= rules.max_review_findings:
        qa_bucket = "TEST_REVIEW"
        next_action = "Good candidate for expert review pack and threshold tuning."
    else:
        qa_bucket = "TEST_TUNE_REQUIRED"
        next_action = "Prioritize for model/threshold/anatomical guard tuning before clinician review."

    return {
        "filename": filename,
        "qa_bucket": qa_bucket,
        "clinical_readiness": clinical_readiness_label(qa_bucket),
        "clinical_review_priority": clinical_priority_label(qa_bucket, stability_score, finding_count),
        "moa_analogy": moa_bucket(max_confidence, stability_score, finding_count),
        "prediction_present": prediction_present,
        "max_confidence_percent": round(max_confidence, 2),
        "finding_count": finding_count,
        "attention_stability_label": stability_label,
        "attention_stability_score": round(stability_score, 4),
        "attention_compactness_score": round(compactness, 4),
        "attention_entropy_score": round(entropy, 4),
        "test_reasons": "; ".join(reasons) if reasons else "none",
        "next_action": next_action,
    }


def summarize(rows: Iterable[dict], rules: TestRuleSet, session_dir: Path) -> dict:
    rows = list(rows)
    bucket_counts = pd.Series([row["qa_bucket"] for row in rows]).value_counts().to_dict() if rows else {}
    moa_counts = pd.Series([row["moa_analogy"] for row in rows]).value_counts().to_dict() if rows else {}
    return {
        "session_dir": str(session_dir),
        "case_count": len(rows),
        "bucket_counts": bucket_counts,
        "moa_counts": moa_counts,
        "clinical_readiness_counts": pd.Series([row["clinical_readiness"] for row in rows]).value_counts().to_dict() if rows else {},
        "rules": asdict(rules),
        "disclaimer": "Test check only. Not diagnostic. Human clinical review is required.",
    }


def run_test_check(session_dir: Path, output_dir: Path | None = None) -> tuple[Path, Path]:
    report_path = session_dir / REPORT_NAME
    if not report_path.exists():
        raise FileNotFoundError(f"Report not found: {report_path}")

    image_summary = pd.read_excel(report_path, sheet_name="Image Summary")
    rules = TestRuleSet()
    rows = [grade_case(row, rules) for _, row in image_summary.iterrows()]

    qa_dir = output_dir or (session_dir / "test_check")
    qa_dir.mkdir(parents=True, exist_ok=True)

    report_csv = qa_dir / "test_check_report.csv"
    shortlist_csv = qa_dir / "test_tune_shortlist.csv"
    summary_json = qa_dir / "test_check_summary.json"

    report_df = pd.DataFrame(rows)
    report_df.to_csv(report_csv, index=False, encoding="utf-8-sig")

    tune_order = {
        "TEST_TUNE_REQUIRED": 0,
        "TEST_NO_FINDING_CHECK": 1,
        "TEST_REVIEW": 2,
        "TEST_PASS": 3,
    }
    shortlist = report_df.copy()
    shortlist["sort_priority"] = shortlist["qa_bucket"].map(tune_order).fillna(9)
    shortlist = shortlist.sort_values(
        by=["sort_priority", "attention_stability_score", "max_confidence_percent"],
        ascending=[True, True, False],
    )
    shortlist = shortlist[shortlist["qa_bucket"].isin(["TEST_TUNE_REQUIRED", "TEST_NO_FINDING_CHECK", "TEST_REVIEW"])]
    shortlist.to_csv(shortlist_csv, index=False, encoding="utf-8-sig")

    summary = summarize(rows, rules, session_dir)
    summary["shortlist_csv"] = str(shortlist_csv)
    summary_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return report_csv, summary_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run non-clinical test check on a MedAI brain output session.")
    parser.add_argument("--session", default="", help="Specific scan session folder. Defaults to latest session.")
    parser.add_argument("--scan-history", default=str(DEFAULT_SCAN_HISTORY), help="Root scan_history folder.")
    parser.add_argument("--output", default="", help="Optional output folder for QA files.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    session_dir = Path(args.session) if args.session else find_latest_session(Path(args.scan_history))
    output_dir = Path(args.output) if args.output else None
    report_csv, summary_json = run_test_check(session_dir, output_dir)

    print("=== MedAI Brain Test Check ===")
    print(f"Session: {session_dir}")
    print(f"Test CSV: {report_csv}")
    print(f"Summary JSON: {summary_json}")
    print("Note: test check only; not diagnostic; clinician review required.")


if __name__ == "__main__":
    main()
