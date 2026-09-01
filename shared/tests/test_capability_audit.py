from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.audit_medai_capabilities import DEFAULT_CONTRACT, markdown, run_audit
from shared.model_registry import registry


class CapabilityAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.audit = run_audit(ROOT, DEFAULT_CONTRACT)

    def test_all_named_modules_are_reported(self) -> None:
        self.assertEqual(set(self.audit["modules"]), {"brain", "wrist", "anatomy", "tumor"})

    def test_active_workflows_have_present_model_weights(self) -> None:
        for module in ("brain", "wrist"):
            check = self.audit["modules"][module]["checks"]["model_governance"]
            self.assertEqual(check["status"], "available", check["details"])

    def test_rejected_anatomy_candidate_has_tooling_without_active_promotion(self) -> None:
        check = self.audit["modules"]["anatomy"]["checks"]["model_governance"]
        self.assertEqual(check["status"], "available", check["details"])
        self.assertNotIn("anatomy_detection_experimental", registry.list_roles())
        self.assertIn("anatomy_detection_experimental", registry.list_candidate_roles())
        self.assertEqual(registry.candidate_validation_issues(), [])

    def test_legacy_tumor_is_excluded_from_parity_score(self) -> None:
        self.assertIsNone(self.audit["modules"]["tumor"]["parity_score"])

    def test_markdown_contains_safety_boundary(self) -> None:
        output = markdown(self.audit)
        self.assertIn("Tooling parity", output)
        self.assertIn("Safety boundary", output)

    def test_active_registry_integrity(self) -> None:
        self.assertEqual(registry.validation_issues(), [])


if __name__ == "__main__":
    unittest.main()
