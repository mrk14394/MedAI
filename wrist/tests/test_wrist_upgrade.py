from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))
sys.path.insert(0, str(ROOT / "wrist/scripts"))

from medai_extensions.gradcam_tools import compute_detection_attention_concentration
from medai_extensions.wrist_input_guard_tools import WristInputGuardConfig, analyze_wrist_input
from build_wrist_dataset_v5_clean import parse_label
from run_wrist_qa import WristQARules, grade_case
from wrist_local_assistant_upgraded import build_gradcam_review_overlay, build_review_panel, compute_metrics


class WristInputGuardTests(unittest.TestCase):
    def test_grayscale_radiograph_like_image_passes(self) -> None:
        gradient = np.tile(np.linspace(0, 255, 512, dtype=np.uint8), (512, 1))
        image = np.dstack([gradient, gradient, gradient])
        result = analyze_wrist_input(image, WristInputGuardConfig())
        self.assertFalse(result.flagged)
        self.assertEqual(result.status, "PASS")

    def test_color_image_is_flagged_without_suppression(self) -> None:
        image = np.zeros((512, 512, 3), dtype=np.uint8)
        image[:, :256] = (0, 0, 255)
        image[:, 256:] = (255, 255, 0)
        result = analyze_wrist_input(image, WristInputGuardConfig())
        self.assertTrue(result.flagged)
        self.assertIn("high_colorfulness", result.reasons)


class DatasetNormalizationTests(unittest.TestCase):
    def test_polygon_is_converted_to_enclosing_box(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            label = Path(folder) / "case.txt"
            label.write_text("0 0.2 0.3 0.6 0.3 0.6 0.7 0.2 0.7\n", encoding="utf-8")
            boxes, polygon_count = parse_label(label)
        self.assertEqual(polygon_count, 1)
        self.assertEqual(boxes, ((0.0, 0.4, 0.5, 0.4, 0.4),))


class WristQATests(unittest.TestCase):
    def test_no_finding_is_not_misgraded_as_unstable_attention(self) -> None:
        row = pd.Series(
            {
                "filename": "normal.jpg",
                "processing_status": "OK",
                "prediction_present": False,
                "input_guard_status": "PASS",
                "attention_stability_score": 0.0,
                "attention_stability_label": "ATTENTION UNSTABLE",
            }
        )
        result = grade_case(row, WristQARules())
        self.assertEqual(result["qa_bucket"], "QA_NO_FINDING_CHECK")

    def test_input_guard_has_priority_over_model_confidence(self) -> None:
        row = pd.Series(
            {
                "filename": "color.png",
                "processing_status": "OK",
                "prediction_present": True,
                "input_guard_status": "REVIEW_INPUT",
                "input_guard_reasons": "high_colorfulness",
                "max_confidence_percent": 99.0,
                "finding_count": 1,
                "attention_stability_score": 0.95,
            }
        )
        result = grade_case(row, WristQARules())
        self.assertEqual(result["qa_bucket"], "QA_INPUT_REVIEW")


class GroundTruthMetricsTests(unittest.TestCase):
    def test_processing_errors_are_excluded_from_metrics(self) -> None:
        summaries = pd.DataFrame(
            [
                {
                    "filename": "ok.png",
                    "processing_status": "OK",
                    "prediction_present": False,
                    "max_confidence_percent": 0.0,
                },
                {
                    "filename": "failed.png",
                    "processing_status": "ERROR_PROCESSING",
                    "prediction_present": False,
                    "max_confidence_percent": 0.0,
                },
            ]
        )
        truth = pd.DataFrame(
            [
                {"Filename": "ok.png", "Has Fracture GT": 0},
                {"Filename": "failed.png", "Has Fracture GT": 1},
            ]
        )
        metrics = compute_metrics(summaries, truth)
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["evaluated_images"], 1)
        self.assertEqual(metrics["false_negative"], 0)


class VisualOutputTests(unittest.TestCase):
    def test_review_panel_uses_readable_two_by_two_layout(self) -> None:
        image = np.full((512, 512, 3), 96, dtype=np.uint8)
        panel = build_review_panel(image, image.copy(), image.copy())
        self.assertGreater(panel.shape[0], 2 * 512)
        self.assertLess(panel.shape[1], int(panel.shape[0] * 1.2))

    def test_gradcam_fallback_is_not_presented_as_real_gradcam(self) -> None:
        image = np.full((256, 256, 3), 96, dtype=np.uint8)
        overlay, label = build_gradcam_review_overlay(
            image,
            np.zeros((256, 256), dtype=np.float32),
            "non_gradcam_fallback",
            "test fallback",
            0.45,
        )
        self.assertEqual(overlay.shape, image.shape)
        self.assertIn("unavailable", label.lower())

    def test_gradcam_concentration_measures_attention_near_detection(self) -> None:
        heatmap = np.zeros((200, 200), dtype=np.float32)
        heatmap[85:115, 85:115] = 1.0
        predictions = [{"x": 100.0, "y": 100.0, "width": 40.0, "height": 40.0, "confidence": 0.9}]
        concentration = compute_detection_attention_concentration(heatmap, predictions)
        self.assertGreater(concentration, 0.95)


if __name__ == "__main__":
    unittest.main()
