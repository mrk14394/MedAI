from __future__ import annotations

import sys
import tempfile
import unittest
import csv
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "brain" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from build_clinical_review_pack import REVIEW_TEMPLATE_FIELDS, limited_group_rows, write_clinical_review_template
from feedback_import import import_feedback
from run_test import TestRuleSet as BrainRuleSet, grade_case


class BrainStage3Tests(unittest.TestCase):
    def test_clean_case_is_review_candidate_not_diagnostic_pass(self) -> None:
        row = pd.Series({
            "filename": "case.png",
            "prediction_present": True,
            "max_confidence_percent": 90,
            "finding_count": 1,
            "attention_stability_score": 0.9,
            "attention_stability_label": "ATTENTION STABLE",
            "attention_compactness_score": 0.8,
            "attention_entropy_score": 0.2,
        })
        graded = grade_case(row, BrainRuleSet())
        self.assertEqual(graded["qa_bucket"], "TEST_PASS")
        self.assertEqual(graded["clinical_readiness"], "Ready for clinician review")

    def test_no_finding_is_kept_for_context_review(self) -> None:
        row = pd.Series({"filename": "negative.png", "prediction_present": False, "finding_count": 0})
        graded = grade_case(row, BrainRuleSet())
        self.assertEqual(graded["qa_bucket"], "TEST_NO_FINDING_CHECK")

    def test_unstable_attention_routes_to_tuning(self) -> None:
        row = pd.Series({
            "filename": "unstable.png",
            "prediction_present": True,
            "max_confidence_percent": 75,
            "finding_count": 1,
            "attention_stability_score": 0.3,
            "attention_stability_label": "ATTENTION UNSTABLE",
            "attention_compactness_score": 0.2,
            "attention_entropy_score": 0.8,
        })
        self.assertEqual(grade_case(row, BrainRuleSet())["qa_bucket"], "TEST_TUNE_REQUIRED")

    def test_group_limit_is_applied_per_bucket(self) -> None:
        rows = [
            {"filename": "a", "qa_bucket": "TEST_PASS"},
            {"filename": "b", "qa_bucket": "TEST_PASS"},
            {"filename": "c", "qa_bucket": "TEST_REVIEW"},
        ]
        self.assertEqual([row["filename"] for row in limited_group_rows(rows, 1)], ["a", "c"])

    def test_review_template_has_complete_expert_schema(self) -> None:
        rows = [{"filename": "a.png", "qa_bucket": "TEST_REVIEW", "finding_count": "1"}]
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "review.csv"
            write_clinical_review_template(rows, output)
            columns = list(pd.read_csv(output).columns)
        self.assertEqual(columns, REVIEW_TEMPLATE_FIELDS)

    def test_feedback_import_validates_and_checksummes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "completed.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=REVIEW_TEMPLATE_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "filename": "case.png",
                    "expert_tumor_present_yes_no_uncertain": "yes",
                    "expert_review_outcome_accept_reject_uncertain": "accept",
                })
            summary = import_feedback(source, Path(temp) / "imported")
            self.assertEqual(summary["reviewed_rows"], 1)
            self.assertEqual(summary["bucket_counts"]["accepted"], 1)
            self.assertEqual(len(summary["source_sha256"]), 64)

    def test_feedback_import_rejects_unknown_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "bad.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=REVIEW_TEMPLATE_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "filename": "case.png",
                    "expert_tumor_present_yes_no_uncertain": "YES",
                    "expert_review_outcome_accept_reject_uncertain": "maybe",
                })
            with self.assertRaises(ValueError):
                import_feedback(source, Path(temp) / "imported")


if __name__ == "__main__":
    unittest.main()
