"""Run non-diagnostic engineering QA on a Wrist assistant session."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd


WRIST_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCAN_HISTORY = WRIST_ROOT / "outputs/wrist_results_upgraded/scan_history"
REPORT_NAME = "Wrist_Fracture_Local_Report_Upgraded.xlsx"


@dataclass(frozen=True)
class WristQARules:
    high_confidence_percent: float = 60.0
    acceptable_confidence_percent: float = 20.0
    minimum_stability_score: float = 0.55
    high_stability_score: float = 0.80
    max_clean_findings: int = 2
    max_review_findings: int = 4


def find_latest_session(root: Path) -> Path:
    reports = [path for path in root.rglob(REPORT_NAME) if path.is_file()]
    if not reports:
        raise FileNotFoundError(f"No {REPORT_NAME} under {root}")
    return max(reports, key=lambda path: path.stat().st_mtime).parent


def as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def number(value: object, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def grade_case(row: pd.Series, rules: WristQARules) -> dict[str, object]:
    filename = str(row.get("filename", ""))
    processing_status = str(row.get("processing_status", "OK"))
    prediction_present = as_bool(row.get("prediction_present", False))
    input_status = str(row.get("input_guard_status", "UNKNOWN"))
    input_reasons = str(row.get("input_guard_reasons", "") or "")
    confidence = number(row.get("max_confidence_percent"))
    findings = int(number(row.get("finding_count")))
    stability = number(row.get("attention_stability_score"), 1.0)
    stability_label = str(row.get("attention_stability_label", "UNKNOWN"))
    reasons: list[str] = []

    if processing_status != "OK":
        bucket = "QA_PROCESSING_ERROR"
        reasons.append(processing_status)
        action = "Repair input/processing failure and rerun before clinical review."
    elif input_status == "REVIEW_INPUT":
        bucket = "QA_INPUT_REVIEW"
        reasons.append("input domain guard flagged: " + (input_reasons or "unspecified"))
        action = "Verify that the image is an adequate wrist radiograph before interpreting AI output."
    elif not prediction_present:
        bucket = "QA_NO_FINDING_CHECK"
        reasons.append("no AI-assisted fracture finding")
        action = "Human review remains required; prioritize if symptoms or image context remain suspicious."
    else:
        if findings > rules.max_review_findings:
            reasons.append("detection clutter")
        if confidence < rules.acceptable_confidence_percent:
            reasons.append("low-confidence finding")
        if stability < rules.minimum_stability_score or stability_label.upper() == "ATTENTION UNSTABLE":
            reasons.append("attention unstable")
        if not reasons and confidence >= rules.high_confidence_percent and stability >= rules.high_stability_score and findings <= rules.max_clean_findings:
            bucket = "QA_PASS"
            action = "Candidate for standard expert review; this is not a diagnostic pass."
        elif confidence >= rules.acceptable_confidence_percent and stability >= rules.minimum_stability_score and findings <= rules.max_review_findings:
            bucket = "QA_REVIEW"
            action = "Include in expert review and operating-threshold analysis."
        else:
            bucket = "QA_TUNE_REQUIRED"
            action = "Prioritize for error analysis before model promotion."

    priority = {
        "QA_PROCESSING_ERROR": 0,
        "QA_INPUT_REVIEW": 1,
        "QA_TUNE_REQUIRED": 2,
        "QA_NO_FINDING_CHECK": 3,
        "QA_REVIEW": 4,
        "QA_PASS": 5,
    }[bucket]
    return {
        "filename": filename,
        "qa_bucket": bucket,
        "qa_priority": priority,
        "processing_status": processing_status,
        "input_guard_status": input_status,
        "input_guard_reasons": input_reasons,
        "prediction_present": prediction_present,
        "max_confidence_percent": round(confidence, 2),
        "finding_count": findings,
        "attention_stability_label": stability_label,
        "attention_stability_score": round(stability, 4),
        "qa_reasons": "; ".join(reasons) if reasons else "none",
        "next_action": action,
        "disclaimer": "Engineering QA only; not diagnostic; human clinical review is required.",
    }


def run_qa(session: Path, output: Path | None = None) -> tuple[Path, Path]:
    report = session / REPORT_NAME
    if not report.is_file():
        raise FileNotFoundError(report)
    image_summary = pd.read_excel(report, sheet_name="Image Summary")
    rules = WristQARules()
    rows = [grade_case(row, rules) for _, row in image_summary.iterrows()]
    qa_dir = output or session / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    qa_report = qa_dir / "wrist_qa_report.csv"
    shortlist = qa_dir / "wrist_review_shortlist.csv"
    summary_path = qa_dir / "wrist_qa_summary.json"
    frame = pd.DataFrame(rows).sort_values(["qa_priority", "attention_stability_score", "max_confidence_percent"], ascending=[True, True, False])
    frame.to_csv(qa_report, index=False, encoding="utf-8-sig")
    frame[frame["qa_bucket"] != "QA_PASS"].to_csv(shortlist, index=False, encoding="utf-8-sig")
    summary = {
        "schema_version": 1,
        "session": str(session.resolve()),
        "case_count": len(frame),
        "bucket_counts": frame["qa_bucket"].value_counts().to_dict(),
        "rules": asdict(rules),
        "qa_report": str(qa_report.resolve()),
        "review_shortlist": str(shortlist.resolve()),
        "disclaimer": "Engineering QA only; not diagnostic; human clinical review is required.",
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return qa_report, summary_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path)
    parser.add_argument("--scan-history", type=Path, default=DEFAULT_SCAN_HISTORY)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    session = args.session.resolve() if args.session else find_latest_session(args.scan_history.resolve())
    report, summary = run_qa(session, args.output.resolve() if args.output else None)
    print(f"Wrist QA report: {report}")
    print(f"Wrist QA summary: {summary}")
    print("Engineering QA only; not diagnostic; human clinical review is required.")


if __name__ == "__main__":
    main()
