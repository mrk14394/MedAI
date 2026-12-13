from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "anatomy/scripts"))
from anatomy_model_selection import inference_settings


class AnatomyModelSelectionTests(unittest.TestCase):
    def setUp(self):
        self.config = {"model_name": "v10", "model_sha256": "a" * 64,
                       "confidence_threshold": 0.07, "iou_threshold": 0.7,
                       "imgsz": 768, "max_detections": 300, "operating_point_source": "validation.json"}
        self.meta = {"sha256": "a" * 64, "lifecycle": "experimental_candidate_only",
                     "display_name": "Anatomy V10 natural", "imgsz": 768,
                     "metrics": {"operating_point_threshold": 0.07}}

    def settings(self, **kwargs):
        return inference_settings(self.config, "v10", self.meta, "a" * 64, registered_default=True, **kwargs)

    def test_default_is_hash_bound_and_never_clinically_approved(self):
        result = self.settings()
        self.assertEqual(result["candidate_model"], "v10")
        self.assertEqual(result["confidence_threshold"], 0.07)
        self.assertEqual(result["imgsz"], 768)
        self.assertEqual(result["max_detections"], 300)
        self.assertFalse(result["rect"])
        self.assertFalse(result["clinical_approval"])
        self.assertTrue(result["review_required"])
        self.assertEqual(result["operating_point_scope"], "development_validation_only")

    def test_hash_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "hash"):
            inference_settings(self.config, "v10", self.meta, "b" * 64, registered_default=True)
        self.meta["sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "hash"):
            self.settings()

    def test_registry_config_name_mismatch_rejected(self):
        self.config["model_name"] = "v9"
        with self.assertRaisesRegex(ValueError, "different models"):
            self.settings()

    def test_stale_config_cannot_silently_use_old_resolution(self):
        self.config["imgsz"] = 640
        with self.assertRaisesRegex(ValueError, "operating point"):
            self.settings()

    def test_overrides_do_not_inherit_validation_claim(self):
        result = self.settings(conf=0.2)
        self.assertEqual(result["operating_point_scope"], "unvalidated_override")
        self.assertIsNone(result["recommended_operating_point_source"])
        result = inference_settings(self.config, "v10", self.meta, "b" * 64, registered_default=False)
        self.assertEqual(result["candidate_model"], "CLI_OVERRIDE")
        self.assertIsNone(result["recommended_operating_point_source"])
        self.assertFalse(result["clinical_approval"])

    def test_invalid_cli_settings_rejected(self):
        for value in (0, 1, float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                self.settings(conf=value)
        for value in (0, 513, 768.0, True):
            with self.assertRaises(ValueError):
                self.settings(imgsz=value)

    def test_v9_and_v10_checkpoint_references_present_and_preserved(self):
        from shared.model_registry import ModelRegistry
        registry = ModelRegistry(ROOT / "shared/MODEL_REGISTRY.json")
        self.assertEqual(registry.candidate_model_name("anatomy_detection_experimental"), "anatomy_multisource_v10_natural")
        self.assertEqual(registry.candidate_model_name("anatomy_detection_reference_v9"), "anatomy_multisource_v9_reference")
        for name in ("anatomy_multisource_v10_natural", "anatomy_multisource_v9_reference"):
            meta = registry.info(name)
            with registry.model_path_for(name).open("rb") as handle:
                actual = hashlib.file_digest(handle, "sha256").hexdigest()
            self.assertEqual(actual, meta["sha256"])
            self.assertFalse(meta["clinical_approval"])
            self.assertFalse(meta["metrics"]["all_validation_gates_passed"])
        self.assertIn("anatomy_fracatlas_v8_context", registry.list_models())

    def test_launcher_uses_config_defaults_unless_explicitly_overridden(self):
        launcher = (ROOT / "anatomy/run_anatomy_assistant.ps1").read_text(encoding="utf-8")
        self.assertIn("$PSBoundParameters.ContainsKey('Conf')", launcher)
        self.assertIn("$PSBoundParameters.ContainsKey('ImgSz')", launcher)
        self.assertNotIn("$Conf = 0.05", launcher)
        self.assertNotIn("$ImgSz = 640", launcher)


if __name__ == "__main__":
    unittest.main()
