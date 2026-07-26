import json
import unittest
from pathlib import Path

from chiron.ward_workflow import (
    build_shift_checklist,
    complete_task,
    release_clinical_task,
    summarize_shift,
)


ROOT = Path(__file__).resolve().parents[2]


class WardWorkflowTests(unittest.TestCase):
    def setUp(self):
        template = json.loads(
            (ROOT / "chiron/config/medicine_ward_template.json").read_text(encoding="utf-8")
        )
        self.checklist = build_shift_checklist(template, "DEMO-SHIFT-001", ["PATIENT-A"])

    def test_medication_is_held_by_default(self):
        task = next(item for item in self.checklist["tasks"] if item["id"] == "medication_oral")
        self.assertEqual(task["status"], "held")
        with self.assertRaises(PermissionError):
            complete_task(
                self.checklist,
                "medication_oral",
                actor_role="registered_nurse",
                evidence_note="demo",
            )

    def test_verified_medication_can_be_documented(self):
        release_clinical_task(
            self.checklist,
            "medication_oral",
            order_verified=True,
            identity_verified=True,
            verifier_role="registered_nurse",
        )
        complete_task(
            self.checklist,
            "medication_oral",
            actor_role="registered_nurse",
            evidence_note="Synthetic test evidence",
        )
        task = next(item for item in self.checklist["tasks"] if item["id"] == "medication_oral")
        self.assertEqual(task["status"], "completed")

    def test_summary_blocks_handover_while_critical_work_open(self):
        summary = summarize_shift(self.checklist)
        self.assertFalse(summary["handover_ready"])
        self.assertIn("handover_receive", summary["open_critical_task_ids"])


if __name__ == "__main__":
    unittest.main()
