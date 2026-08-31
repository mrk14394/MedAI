from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "wrist" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from import_wrist_expert_feedback import ALLOWED, import_feedback


FIELDS = [
    "case_id",
    "filename",
    "ai_prediction_present",
    "ai_max_confidence_percent",
    *ALLOWED,
]


def reviewed_row() -> dict[str, str]:
    return {
        "case_id": "WRIST-0001",
        "filename": "case.png",
        "ai_prediction_present": "YES",
        "ai_max_confidence_percent": "80",
        "expert_fracture_present": "YES",
        "ai_finding_correct": "YES",
        "ai_missed_fracture": "NO",
        "ai_false_positive": "NO",
        "image_quality": "GOOD",
        "exclude_from_training": "NO",
    }


class WristFeedbackImportTests(unittest.TestCase):
    def write_rows(self, path: Path, rows: list[dict[str, str]]) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def test_valid_feedback_is_checksummed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "review.csv"
            self.write_rows(source, [reviewed_row()])
            summary = import_feedback(source, Path(temp) / "imported")
            self.assertEqual(summary["reviewed_rows"], 1)
            self.assertEqual(len(summary["source_sha256"]), 64)
            self.assertTrue((Path(temp) / "imported" / "validated_wrist_expert_feedback.csv").is_file())

    def test_duplicate_case_ids_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "review.csv"
            second = reviewed_row()
            second["filename"] = "other.png"
            self.write_rows(source, [reviewed_row(), second])
            with self.assertRaises(ValueError):
                import_feedback(source, Path(temp) / "imported")

    def test_invalid_review_value_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "review.csv"
            row = reviewed_row()
            row["image_quality"] = "PERFECT"
            self.write_rows(source, [row])
            with self.assertRaises(ValueError):
                import_feedback(source, Path(temp) / "imported")


if __name__ == "__main__":
    unittest.main()
