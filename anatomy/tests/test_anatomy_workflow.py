from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "anatomy/scripts"
SHARED = ROOT / "shared"
for path in (ROOT, SCRIPTS, SHARED):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from anatomy.scripts.build_anatomy_review_pack import build_review_pack
from anatomy.scripts.import_anatomy_expert_feedback import import_feedback
from anatomy.scripts.run_anatomy_qa import classify, run_qa
from medai_extensions.anatomy_input_guard_tools import (
    AnatomyInputGuardConfig,
    analyze_anatomy_input,
)
from model_registry import registry


SUMMARY_FIELDS = [
    "case_id",
    "filename",
    "processing_status",
    "prediction_present",
    "finding_count",
    "max_confidence_percent",
    "input_guard_status",
    "input_guard_flagged",
    "input_guard_reasons",
    "body_region_status",
]


class AnatomyWorkflowTests(unittest.TestCase):
    def test_candidate_is_resolvable_but_never_active(self) -> None:
        self.assertEqual(
            registry.candidate_model_name("anatomy_detection_experimental"),
            "anatomy_multisource_v10_natural",
        )
        self.assertTrue(registry.candidate_model_path("anatomy_detection_experimental").is_file())
        self.assertNotIn("anatomy_detection_experimental", registry.list_roles())
        self.assertEqual(registry.candidate_validation_issues(), [])

    def test_input_guard_passes_grayscale_technical_quality_but_keeps_region_unverified(self) -> None:
        gradient = np.tile(np.arange(256, dtype=np.uint8), (320, 2))
        image = np.dstack([gradient, gradient, gradient])
        result = analyze_anatomy_input(image, AnatomyInputGuardConfig())
        self.assertFalse(result.flagged)
        self.assertEqual(result.status, "PASS_TECHNICAL_REGION_UNVERIFIED")
        self.assertFalse(result.region_verified)

    def test_input_guard_flags_color_non_radiograph(self) -> None:
        image = np.zeros((320, 320, 3), dtype=np.uint8)
        image[:, :160] = (255, 0, 0)
        image[:, 160:] = (0, 0, 255)
        result = analyze_anatomy_input(image, AnatomyInputGuardConfig())
        self.assertTrue(result.flagged)
        self.assertIn("high_colorfulness", result.reasons)

    def test_no_finding_is_high_priority_review(self) -> None:
        bucket, priority, _ = classify(
            {
                "processing_status": "OK",
                "prediction_present": "False",
                "input_guard_flagged": "False",
                "max_confidence_percent": "0",
            }
        )
        self.assertEqual(bucket, "NO_FINDING_HIGH_PRIORITY_REVIEW")
        self.assertEqual(priority, 1)

    def test_qa_review_pack_feedback_chain(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            session = Path(temporary) / "session"
            panels = session / "review_panels"
            panels.mkdir(parents=True)
            (panels / "case.png").write_bytes(b"panel")
            row = {
                "case_id": "ANATOMY-0001",
                "filename": "case.png",
                "processing_status": "OK",
                "prediction_present": "False",
                "finding_count": "0",
                "max_confidence_percent": "0",
                "input_guard_status": "PASS_TECHNICAL_REGION_UNVERIFIED",
                "input_guard_flagged": "False",
                "input_guard_reasons": "",
                "body_region_status": "UNVERIFIED",
            }
            with (session / "image_summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=SUMMARY_FIELDS)
                writer.writeheader()
                writer.writerow(row)
            qa_report, qa_summary = run_qa(session)
            self.assertTrue(qa_report.is_file())
            self.assertEqual(json.loads(qa_summary.read_text())["case_count"], 1)

            pack = Path(temporary) / "review_pack"
            manifest = build_review_pack(session, pack)
            self.assertEqual(manifest["case_count"], 1)
            template = pack / "anatomy_expert_review_template.csv"
            with template.open("r", encoding="utf-8-sig", newline="") as handle:
                reviewed = list(csv.DictReader(handle))
                fields = list(reviewed[0])
            reviewed[0].update(
                {
                    "expert_fracture_present": "YES",
                    "ai_finding_correct": "NO",
                    "ai_missed_fracture": "YES",
                    "ai_false_positive": "NO",
                    "image_quality": "GOOD",
                    "exclude_from_analysis": "NO",
                }
            )
            completed = Path(temporary) / "completed.csv"
            with completed.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fields)
                writer.writeheader()
                writer.writerows(reviewed)
            summary = import_feedback(completed, Path(temporary) / "feedback")
            self.assertEqual(summary["reviewed_rows"], 1)
            self.assertEqual(summary["missed_fracture_count"], 1)

    def test_operating_point_is_frozen_at_evaluated_threshold(self) -> None:
        config = json.loads((ROOT / "anatomy/anatomy_local_assistant_config.json").read_text())
        self.assertEqual(config["confidence_threshold"], 0.07)
        self.assertEqual(config["imgsz"], 768)
        self.assertEqual(config["max_detections"], 300)
        self.assertFalse(config["clinical_approval"])
        self.assertEqual(config["promotion_status"], "DO_NOT_PROMOTE")


if __name__ == "__main__":
    unittest.main()
