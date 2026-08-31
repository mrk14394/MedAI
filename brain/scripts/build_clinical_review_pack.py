"""Build a Stage 3 clinical review pack from a MedAI brain run.

Purpose:
    Prepare MedAI brain outputs for clinician/radiologist review without making
    diagnostic claims. This is a packaging tool, not an inference tool.

Inputs:
    - A brain assistant output session.
    - Optional run_test output from session/test_check/test_check_report.csv.

Outputs:
    - review images grouped by clinical readiness.
    - clinical_review_template.csv for expert ground-truth feedback.
    - source reports, summaries, heatmaps, and logs.
"""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

BRAIN_ROOT = Path(__file__).resolve().parent.parent
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
REPORT_NAME = "Brain_Tumor_Local_Report_Upgraded.xlsx"
TEST_REPORT_RELATIVE = Path("test_check") / "test_check_report.csv"

GROUP_FOLDER_NAMES = {
    "TEST_PASS": "01_ready_for_clinician_review",
    "TEST_REVIEW": "02_clinician_review_advised",
    "TEST_TUNE_REQUIRED": "03_technical_tuning_recommended",
    "TEST_NO_FINDING_CHECK": "04_no_ai_finding_context_review",
}

REVIEW_TEMPLATE_FIELDS = [
    "filename",
    "clinical_readiness",
    "clinical_review_priority",
    "ai_confidence_percent",
    "ai_attention_stability",
    "ai_finding_count",
    "expert_tumor_present_yes_no_uncertain",
    "expert_accepted_location",
    "expert_accepted_box_x1_y1_x2_y2",
    "expert_primary_class_or_subtype",
    "expert_review_outcome_accept_reject_uncertain",
    "expert_notes",
]


def latest_session(base: Path) -> Path:
    sessions = sorted([path for path in base.iterdir() if path.is_dir()], key=lambda p: p.name, reverse=True)
    if not sessions:
        raise FileNotFoundError(f"No sessions found under {base}")
    return sessions[0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Stage 3 clinical review pack from a MedAI brain output session.")
    parser.add_argument("--session", default="", help="Specific output session folder. Defaults to latest patient session.")
    parser.add_argument("--patient-id", default="BRAIN-LOCAL-DEMO")
    parser.add_argument("--output", default=str(BRAIN_ROOT / "validation" / "clinical_review_pack"))
    parser.add_argument("--max-per-group", type=int, default=0, help="Optional cap per readiness group. 0 means copy all.")
    return parser.parse_args()


def copy_if_exists(src: Path, dst: Path) -> None:
    if src.exists() and src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def read_test_rows(session: Path) -> list[dict[str, str]]:
    test_report = session / TEST_REPORT_RELATIVE
    if not test_report.exists():
        return []
    with test_report.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def image_lookup(session: Path) -> dict[str, Path]:
    return {path.name: path for path in session.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS}


def original_image_lookup() -> dict[str, Path]:
    input_dir = BRAIN_ROOT / "inputs" / "brain_images"
    if not input_dir.exists():
        return {}
    return {path.name: path for path in input_dir.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS}


def limited_group_rows(rows: list[dict[str, str]], max_per_group: int) -> list[dict[str, str]]:
    if max_per_group <= 0:
        return rows
    counts: dict[str, int] = {}
    selected: list[dict[str, str]] = []
    for row in rows:
        bucket = row.get("qa_bucket", "UNKNOWN")
        current = counts.get(bucket, 0)
        if current >= max_per_group:
            continue
        selected.append(row)
        counts[bucket] = current + 1
    return selected


def write_clinical_review_template(rows: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=REVIEW_TEMPLATE_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "filename": row.get("filename", ""),
                    "clinical_readiness": row.get("clinical_readiness", "Human review required"),
                    "clinical_review_priority": row.get("clinical_review_priority", "Review priority"),
                    "ai_confidence_percent": row.get("max_confidence_percent", ""),
                    "ai_attention_stability": row.get("attention_stability_label", ""),
                    "ai_finding_count": row.get("finding_count", ""),
                    "expert_tumor_present_yes_no_uncertain": "",
                    "expert_accepted_location": "",
                    "expert_accepted_box_x1_y1_x2_y2": "",
                    "expert_primary_class_or_subtype": "",
                    "expert_review_outcome_accept_reject_uncertain": "",
                    "expert_notes": "",
                }
            )


def copy_grouped_review_images(session: Path, pack_root: Path, rows: list[dict[str, str]]) -> None:
    annotated = image_lookup(session)
    originals = original_image_lookup()
    for row in rows:
        filename = row.get("filename", "")
        bucket = row.get("qa_bucket", "UNKNOWN")
        group = GROUP_FOLDER_NAMES.get(bucket, "99_other_review_required")
        case_dir = pack_root / "cases_by_readiness" / group / Path(filename).stem

        copy_if_exists(originals.get(filename, Path()), case_dir / "original" / filename)
        copy_if_exists(annotated.get(filename, Path()), case_dir / "annotated" / filename)
        copy_if_exists(session / "heatmaps" / filename, case_dir / "heatmap_overlay" / filename)
        copy_if_exists(session / "raw_heatmaps" / filename, case_dir / "raw_heatmap" / filename)

        for gradcam in (session / "classifier_gradcam").glob(f"{Path(filename).stem}*_gradcam.png"):
            copy_if_exists(gradcam, case_dir / "classifier_gradcam" / gradcam.name)


def copy_session_artifacts(session: Path, pack_root: Path) -> None:
    for subfolder in ["summaries", "run_logs", "test_check"]:
        src_dir = session / subfolder
        if src_dir.exists():
            shutil.copytree(src_dir, pack_root / subfolder)

    for report in session.glob("*.xlsx"):
        copy_if_exists(report, pack_root / "reports" / report.name)
    for metrics in session.glob("*.json"):
        copy_if_exists(metrics, pack_root / "reports" / metrics.name)


def write_readme(pack_root: Path, session: Path, rows: list[dict[str, str]]) -> None:
    counts: dict[str, int] = {}
    for row in rows:
        label = row.get("clinical_readiness", "Human review required")
        counts[label] = counts.get(label, 0) + 1

    count_lines = "\n".join(f"- {label}: {count}" for label, count in sorted(counts.items())) or "- No test rows found"
    readme_text = f"""# MedAI Brain Clinical Review Pack

Source session:
`{session}`

This pack is prepared for Stage 3 clinical review preparation.
It contains AI-assisted outputs only. It is not a diagnosis and does not contain expert ground truth yet.

## Review Groups

{count_lines}

## Recommended Review Flow

1. Open `clinical_review_template.csv`.
2. Review cases inside `cases_by_readiness/`.
3. Compare original image, annotated image, heatmap overlay, and raw heatmap.
4. Fill expert fields only when a qualified reviewer is available.
5. Return the completed CSV for later metric calculation.

## Safety Note

MedAI is designed to assist medical personnel only.
Human clinical review is required for all outputs.
"""
    (pack_root / "README_FOR_CLINICAL_REVIEW.md").write_text(readme_text, encoding="utf-8")


def main() -> None:
    args = parse_args()
    if args.session:
        session = Path(args.session)
    else:
        base = BRAIN_ROOT / "outputs" / "brain_results_upgraded" / "scan_history" / args.patient_id
        session = latest_session(base)

    pack_root = Path(args.output)
    if pack_root.exists():
        shutil.rmtree(pack_root)
    pack_root.mkdir(parents=True, exist_ok=True)

    rows = read_test_rows(session)
    rows = limited_group_rows(rows, args.max_per_group)
    if not rows:
        raise FileNotFoundError(f"No test report rows found. Run brain/run_test.ps1 first. Session: {session}")

    copy_grouped_review_images(session, pack_root, rows)
    copy_session_artifacts(session, pack_root)
    write_clinical_review_template(rows, pack_root / "clinical_review_template.csv")
    write_readme(pack_root, session, rows)

    print(f"Clinical review pack created: {pack_root}")
    print(f"Source session: {session}")
    print(f"Cases included: {len(rows)}")


if __name__ == "__main__":
    main()
