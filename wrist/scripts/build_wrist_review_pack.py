"""Build a portable expert-review pack from a Wrist assistant session."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from run_wrist_qa import REPORT_NAME, run_qa


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-cases", type=int, default=200)
    args = parser.parse_args()
    session = args.session.resolve()
    report = session / REPORT_NAME
    if not report.is_file():
        raise FileNotFoundError(report)
    qa_report = session / "qa/wrist_qa_report.csv"
    if not qa_report.is_file():
        qa_report, _ = run_qa(session)

    output = args.output.resolve() if args.output else session / "clinical_review_pack"
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite review pack: {output}")
    panels = output / "review_panels"
    panels.mkdir(parents=True, exist_ok=False)

    qa = pd.read_csv(qa_report)
    summaries = pd.read_excel(report, sheet_name="Image Summary")
    merged = qa.merge(summaries, on="filename", how="left", suffixes=("_qa", ""))
    merged = merged.sort_values(["qa_priority", "attention_stability_score_qa", "max_confidence_percent_qa"], ascending=[True, True, False]).head(args.max_cases)

    rows: list[dict[str, object]] = []
    missing_panels: list[str] = []
    for index, (_, case) in enumerate(merged.iterrows(), 1):
        filename = str(case["filename"])
        source_panel = session / "review_panels" / filename
        panel_name = f"CASE-{index:04d}_{filename}"
        if source_panel.is_file():
            shutil.copy2(source_panel, panels / panel_name)
        else:
            panel_name = ""
            missing_panels.append(filename)
        rows.append(
            {
                "case_id": f"WRIST-{index:04d}",
                "filename": filename,
                "review_panel": panel_name,
                "qa_bucket": case.get("qa_bucket", ""),
                "ai_prediction_present": case.get("prediction_present", ""),
                "ai_max_confidence_percent": case.get("max_confidence_percent", ""),
                "ai_finding_count": case.get("finding_count", ""),
                "input_guard_status": case.get("input_guard_status", ""),
                "attention_stability_score": case.get("attention_stability_score", ""),
                "reviewer_name": "",
                "review_date": "",
                "expert_fracture_present": "",
                "expert_fracture_location": "",
                "ai_finding_correct": "",
                "ai_missed_fracture": "",
                "ai_false_positive": "",
                "image_quality": "",
                "exclude_from_training": "",
                "expert_comments": "",
            }
        )

    template = output / "wrist_expert_review_template.csv"
    pd.DataFrame(rows).to_csv(template, index=False, encoding="utf-8-sig")
    guide = output / "REVIEW_GUIDE.md"
    guide.write_text(
        "# Wrist expert review guide\n\n"
        "This pack supports expert audit; it is not a diagnostic report. Review the original radiograph when available.\n\n"
        "Use YES / NO / UNCERTAIN for `expert_fracture_present` and `ai_finding_correct`; YES / NO for "
        "`ai_missed_fracture`, `ai_false_positive`, and `exclude_from_training`; GOOD / ACCEPTABLE / POOR for `image_quality`.\n"
        "Do not infer fracture truth from AI confidence or the heatmap.\n",
        encoding="utf-8",
    )
    manifest = {
        "schema_version": 1,
        "session": str(session),
        "case_count": len(rows),
        "template": str(template),
        "missing_review_panels": missing_panels,
        "disclaimer": "Expert review support only; not diagnostic.",
    }
    (output / "review_pack_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrist review pack: {output}")
    print(f"Cases: {len(rows)} | Missing panels: {len(missing_panels)}")


if __name__ == "__main__":
    main()
