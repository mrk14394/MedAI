from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.clinical_metrics import BinaryCase, compute_binary_metrics, parse_binary
from tools.build_clinical_metrics_report import build_report, load_cases


class ClinicalMetricsTests(unittest.TestCase):
    def test_confusion_metrics_and_auc(self) -> None:
        cases = [
            BinaryCase("tp", True, True, 0.9),
            BinaryCase("fn", True, False, 0.4),
            BinaryCase("fp", False, True, 0.6),
            BinaryCase("tn", False, False, 0.1),
        ]
        report = compute_binary_metrics(cases, positive_label="finding")
        self.assertEqual(report["confusion_matrix"], {"true_positive": 1, "false_positive": 1, "true_negative": 1, "false_negative": 1})
        self.assertAlmostEqual(report["metrics"]["sensitivity"], 0.5)
        self.assertAlmostEqual(report["metrics"]["specificity"], 0.5)
        self.assertAlmostEqual(report["metrics"]["roc_auc"], 0.75)
        self.assertAlmostEqual(report["metrics"]["average_precision"], 0.8333333333)

    def test_undefined_metrics_stay_none(self) -> None:
        report = compute_binary_metrics([BinaryCase("only-positive", True, False)], positive_label="finding")
        self.assertEqual(report["status"], "limited_single_class_ground_truth")
        self.assertIsNone(report["metrics"]["specificity"])
        self.assertIsNone(report["metrics"]["roc_auc"])

    def test_unknown_expert_label_is_not_silently_dropped(self) -> None:
        with self.assertRaises(ValueError):
            parse_binary("probably", field_name="expert_truth")

    def test_brain_adapter_excludes_unreviewed_rows(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "brain.csv"
            fields = [
                "filename",
                "expert_tumor_present_yes_no_uncertain",
                "ai_finding_count",
                "ai_confidence_percent",
            ]
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerow({"filename": "a.png", "expert_tumor_present_yes_no_uncertain": "YES", "ai_finding_count": "1", "ai_confidence_percent": "80"})
                writer.writerow({"filename": "b.png", "expert_tumor_present_yes_no_uncertain": "UNCERTAIN", "ai_finding_count": "0", "ai_confidence_percent": ""})
            cases, accounting = load_cases("brain", path)
            self.assertEqual(len(cases), 1)
            self.assertEqual(accounting["exclusion_counts"]["not_reviewed_or_uncertain"], 1)
            self.assertEqual(cases[0].score, 0.8)

    def test_duplicate_included_cases_are_rejected(self) -> None:
        cases = [BinaryCase("same", True, True), BinaryCase("same", False, False)]
        with self.assertRaises(ValueError):
            compute_binary_metrics(cases, positive_label="finding")

    def test_versioned_report_is_written_and_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "brain.csv"
            fields = [
                "filename",
                "expert_tumor_present_yes_no_uncertain",
                "ai_finding_count",
                "ai_confidence_percent",
            ]
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerow({"filename": "positive.png", "expert_tumor_present_yes_no_uncertain": "YES", "ai_finding_count": "1", "ai_confidence_percent": "90"})
                writer.writerow({"filename": "negative.png", "expert_tumor_present_yes_no_uncertain": "NO", "ai_finding_count": "0", "ai_confidence_percent": "10"})
            output = Path(temp) / "report"
            json_path, markdown_path = build_report("brain", source, output)
            report = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "expert_review_metrics_available")
            self.assertTrue(markdown_path.is_file())
            self.assertEqual(len(report["source_sha256"]), 64)
            with self.assertRaises(FileExistsError):
                build_report("brain", source, output)


if __name__ == "__main__":
    unittest.main()
