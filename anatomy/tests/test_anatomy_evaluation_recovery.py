from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "anatomy/scripts"))
from evaluate_anatomy_multisource_v9 import (  # noqa: E402
    image_list_sha256, predict_bounded_cases, prediction_chunks,
    prediction_protocol, validate_operating_point, bootstrap_local_dependencies,
    validation_subset,
)


class FakeModel:
    def __init__(self, behavior="normal"):
        self.callbacks = {"on_predict_batch_start": []}
        self.calls = []
        self.behavior = behavior

    def add_callback(self, event, callback):
        self.callbacks[event].append(callback)

    def predict(self, **kwargs):
        self.calls.append(kwargs)
        paths = Path(kwargs["source"]).read_text().splitlines()
        if self.behavior == "skip":
            paths = paths[:-1]
        if self.behavior == "duplicate":
            paths = [paths[0], paths[0]]
        for batch in prediction_chunks(paths, kwargs["batch"]):
            guarded_paths = batch * 10 if self.behavior == "oversize" else batch
            predictor = SimpleNamespace(batch=(guarded_paths, [], []))
            for callback in self.callbacks["on_predict_batch_start"]:
                callback(predictor)
            for path in batch:
                yield SimpleNamespace(path=path, orig_shape=(16, 16), boxes=None)


class EvaluationRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "images").mkdir()
        (self.root / "labels").mkdir()
        self.output = self.root / "output"
        self.output.mkdir()
        self.images = []
        for index in range(11):
            image = self.root / "images" / f"image_{index:02d}.png"
            image.write_bytes(b"fake image; only the mocked predictor reads it")
            (self.root / "labels" / image.with_suffix(".txt").name).write_text("")
            self.images.append(image)
        self.args = argparse.Namespace(batch=3, imgsz=768, iou=0.7, match_iou=0.5, device="0")

    def tearDown(self):
        self.temporary.cleanup()

    def operating_point(self):
        return {
            "selection_split": "validation", "complete_validation": True,
            "weights_sha256": "weights", "dataset_audit_sha256": "audit",
            "image_list_sha256": image_list_sha256(self.images), "case_count": len(self.images),
            "prediction_protocol": prediction_protocol(self.args), "threshold": 0.1,
        }

    def test_chunks_are_bounded_and_cover_exactly_once(self):
        chunks = list(prediction_chunks(self.images, 3))
        self.assertEqual([len(chunk) for chunk in chunks], [3, 3, 3, 2])
        self.assertEqual([path for chunk in chunks for path in chunk], self.images)

    def test_invalid_batch_rejected(self):
        with self.assertRaises(ValueError):
            list(prediction_chunks(self.images, 0))

    def test_smoke_subset_is_spread_and_unique(self):
        self.assertEqual(validation_subset(self.images, 3), [self.images[0], self.images[3], self.images[7]])
        self.assertEqual(validation_subset(self.images, 0), self.images)

    @patch("evaluate_anatomy_multisource_v9.runtime_memory", return_value={"available_ram_mib": 8192})
    def test_prediction_is_bounded_complete_and_auditable(self, _memory):
        model = FakeModel()
        cases, telemetry = predict_bounded_cases(model, self.images, self.output, self.args)
        self.assertEqual(len(cases), 11)
        self.assertEqual(len(model.calls), 1)
        self.assertIsInstance(model.calls[0]["source"], str)
        self.assertTrue(model.calls[0]["source"].endswith(".txt"))
        self.assertTrue(all(call["stream"] and call["rect"] is False for call in model.calls))
        self.assertEqual(telemetry["max_actual_batch"], 3)
        self.assertEqual(model.callbacks["on_predict_batch_start"], [])
        self.assertEqual(len((self.output / "case_predictions.jsonl").read_text().splitlines()), 11)
        self.assertEqual(json.loads((self.output / "progress.json").read_text())["completed"], 11)

    @patch("evaluate_anatomy_multisource_v9.runtime_memory", return_value={"available_ram_mib": 8192})
    def test_loader_skips_are_not_silent(self, _memory):
        with self.assertRaisesRegex(ValueError, "skipped"):
            predict_bounded_cases(FakeModel("skip"), self.images, self.output, self.args)

    def test_duplicate_source_is_rejected_before_prediction(self):
        model = FakeModel()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            predict_bounded_cases(model, [self.images[0]] * 2, self.output, self.args)
        self.assertEqual(model.calls, [])

    def test_actual_oversized_batch_is_rejected(self):
        model = FakeModel("oversize")
        with self.assertRaisesRegex(RuntimeError, "unsafe prediction batch"):
            predict_bounded_cases(model, self.images, self.output, self.args)
        self.assertEqual(model.callbacks["on_predict_batch_start"], [])

    @patch("evaluate_anatomy_multisource_v9.runtime_memory", return_value={"available_ram_mib": 8192})
    def test_duplicate_result_is_rejected(self, _memory):
        with self.assertRaisesRegex(ValueError, "duplicate prediction"):
            predict_bounded_cases(FakeModel("duplicate"), self.images, self.output, self.args)

    @patch("evaluate_anatomy_multisource_v9.runtime_memory", return_value={"available_ram_mib": 128})
    def test_low_ram_stops_before_next_chunk(self, _memory):
        model = FakeModel()
        with self.assertRaisesRegex(RuntimeError, "below 512"):
            predict_bounded_cases(model, self.images, self.output, self.args)
        self.assertEqual(len(model.calls), 1)

    def test_validation_frozen_operating_point_accepted(self):
        self.assertEqual(validate_operating_point(self.operating_point(), "weights", "audit", self.images, self.args), 0.1)

    def test_test_selected_and_smoke_selected_operating_points_rejected(self):
        for change in ({"selection_split": "test"}, {"complete_validation": False}):
            with self.subTest(change=change):
                point = self.operating_point() | change
                with self.assertRaisesRegex(ValueError, "complete validation"):
                    validate_operating_point(point, "weights", "audit", self.images, self.args)

    def test_changed_weights_dataset_membership_and_protocol_rejected(self):
        for key, value in (("weights_sha256", "other"), ("dataset_audit_sha256", "other"),
                           ("image_list_sha256", "other"), ("case_count", 1), ("prediction_protocol", {})):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "provenance mismatch"):
                    validate_operating_point(self.operating_point() | {key: value}, "weights", "audit", self.images, self.args)

    def test_threshold_outside_grid_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            validate_operating_point(self.operating_point() | {"threshold": 0.123456}, "weights", "audit", self.images, self.args)

    @unittest.skipUnless(os.environ.get("MEDAI_LOADER_REGRESSION") == "1", "optional installed-runtime regression")
    def test_installed_ultralytics_loader_batch_semantics(self):
        bootstrap_local_dependencies()
        from PIL import Image
        from ultralytics.data.build import load_inference_source

        for image in self.images:
            Image.new("RGB", (8, 8)).save(image)
        unbounded = load_inference_source([str(path) for path in self.images], batch=3)
        self.assertEqual(unbounded.bs, 11)
        self.assertEqual(len(next(iter(unbounded))[0]), 11)
        actual = []
        for chunk in prediction_chunks(self.images, 3):
            loader = load_inference_source([str(path) for path in chunk], batch=3)
            actual.append(len(next(iter(loader))[0]))
        self.assertEqual(actual, [3, 3, 3, 2])
        manifest = self.root / "sources.txt"
        manifest.write_text("\n".join(str(path) for path in self.images) + "\n")
        disk_loader = load_inference_source(str(manifest), batch=3)
        batches = list(disk_loader)
        self.assertEqual([len(batch[0]) for batch in batches], [3, 3, 3, 2])
        self.assertEqual([path for batch in batches for path in batch[0]], [str(path) for path in self.images])

    @unittest.skipUnless(os.environ.get("MEDAI_LOADER_REGRESSION") == "1", "optional installed-runtime regression")
    def test_uint16_disk_decoder_matches_validation_not_pil_clamping(self):
        bootstrap_local_dependencies()
        import cv2
        import numpy as np
        from PIL import Image
        from ultralytics.data.build import load_inference_source

        pixels = np.array([[0, 1000, 30000, 65535]] * 4, dtype=np.uint16)
        source = self.root / "sixteen_bit.png"
        Image.fromarray(pixels).save(source)
        manifest = self.root / "sixteen_bit.txt"
        manifest.write_text(str(source) + "\n")
        decoded = next(iter(load_inference_source(str(manifest), batch=1)))[1][0]
        np.testing.assert_array_equal(decoded, cv2.imread(str(source), cv2.IMREAD_COLOR))
        with Image.open(source) as image:
            self.assertFalse(np.array_equal(decoded, np.asarray(image.convert("RGB"))))


if __name__ == "__main__":
    unittest.main()
