"""Build a portable expert-review pack from an Anatomy candidate session."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

from run_anatomy_qa import run_qa


TEMPLATE_FIELDS = [
    "case_id",
    "filename",
    "review_panel",
    "qa_bucket",
    "ai_prediction_present",
    "ai_finding_count",
    "ai_max_confidence_percent",
    "input_guard_status",
    "body_region_status",
    "reviewer_name",
    "review_date",
    "expert_fracture_present",
    "expert_fracture_location",
    "expert_accepted_box_x1_y1_x2_y2",
    "ai_finding_correct",
    "ai_missed_fracture",
    "ai_false_positive",
    "image_quality",
    "exclude_from_analysis",
    "expert_comments",
]


def build_review_pack(session: Path, output: Path, max_cases: int = 200) -> dict[str, object]:
    session = session.resolve()
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite review pack: {output}")
    qa_report = session / "qa/anatomy_qa_report.csv"
    if not qa_report.is_file():
        qa_report, _ = run_qa(session)
    with qa_report.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows.sort(key=lambda row: (int(row.get("qa_priority", "9")), -float(row.get("max_confidence_percent") or 0)))
    rows = rows[: max(0, max_cases)] if max_cases else rows
    panels = output / "review_panels"
    panels.mkdir(parents=True, exist_ok=False)
    template_rows: list[dict[str, object]] = []
    missing: list[str] = []
    for index, row in enumerate(rows, 1):
        filename = row["filename"]
        source = session / "review_panels" / filename
        panel_name = f"CASE-{index:04d}_{filename}"
        if source.is_file():
            shutil.copy2(source, panels / panel_name)
        else:
            missing.append(filename)
            panel_name = ""
        template_rows.append(
            {
                "case_id": row.get("case_id") or f"ANATOMY-{index:04d}",
                "filename": filename,
                "review_panel": panel_name,
                "qa_bucket": row.get("qa_bucket", ""),
                "ai_prediction_present": row.get("prediction_present", ""),
                "ai_finding_count": row.get("finding_count", ""),
                "ai_max_confidence_percent": row.get("max_confidence_percent", ""),
                "input_guard_status": row.get("input_guard_status", ""),
                "body_region_status": row.get("body_region_status", "UNVERIFIED"),
                **{field: "" for field in TEMPLATE_FIELDS[9:]},
            }
        )
    template = output / "anatomy_expert_review_template.csv"
    with template.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=TEMPLATE_FIELDS)
        writer.writeheader()
        writer.writerows(template_rows)
    (output / "REVIEW_GUIDE.md").write_text(
        "# Anatomy experimental review guide\n\n"
        "Review the original radiograph whenever possible. The candidate failed promotion gates, and a no-finding result does not exclude fracture.\n\n"
        "Use YES / NO / UNCERTAIN for `expert_fracture_present` and `ai_finding_correct`; YES / NO for "
        "`ai_missed_fracture`, `ai_false_positive`, and `exclude_from_analysis`; GOOD / ACCEPTABLE / POOR for `image_quality`.\n\n"
        "Do not infer ground truth from confidence, Grad-CAM, or legacy box-derived heatmaps. "
        "Read the explanation label: Grad-CAM explains only the numbered top finding, not every box. "
        "GENERATION_FAILED / EMPTY_MAP / NO_DETECTION do not mean normal. "
        "Attribution colors are relative, not probabilities or lesion boundaries.\n",
        encoding="utf-8",
    )
    manifest = {
        "schema_version": 1,
        "source_session": str(session),
        "case_count": len(template_rows),
        "missing_review_panels": missing,
        "model_lifecycle": "experimental_candidate_only",
        "disclaimer": "Expert error-analysis support only; not diagnostic.",
    }
    (output / "review_pack_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-cases", type=int, default=200)
    args = parser.parse_args()
    output = args.output or args.session / "clinical_review_pack"
    manifest = build_review_pack(args.session, output, args.max_cases)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
