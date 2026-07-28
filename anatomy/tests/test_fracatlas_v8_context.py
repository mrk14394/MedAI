from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_fracatlas_v8_context.py"
SPEC = importlib.util.spec_from_file_location("build_fracatlas_v8_context", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class ContextCropTests(unittest.TestCase):
    def test_crop_contains_all_boxes_and_adds_context(self) -> None:
        boxes = [
            (0, 0.50, 0.50, 0.10, 0.08),
            (0, 0.62, 0.55, 0.06, 0.05),
        ]
        crop = MODULE.context_crop_window(1000, 800, boxes)
        left, top, right, bottom = crop
        self.assertLessEqual(left, 450)
        self.assertLessEqual(top, 368)
        self.assertGreaterEqual(right, 650)
        self.assertGreaterEqual(bottom, 460)
        self.assertGreater(right - left, 200)
        self.assertGreater(bottom - top, 92)

    def test_transformed_boxes_remain_valid(self) -> None:
        boxes = [(0, 0.08, 0.10, 0.06, 0.04)]
        crop = MODULE.context_crop_window(1000, 800, boxes)
        transformed = MODULE.transform_boxes(boxes, 1000, 800, crop)
        self.assertEqual(len(transformed), 1)
        _, x, y, width, height = transformed[0]
        self.assertGreater(min(x, y, width, height), 0)
        self.assertLessEqual(x + width / 2, 1)
        self.assertLessEqual(y + height / 2, 1)

    def test_yolo_round_trip(self) -> None:
        boxes = [(0, 0.5, 0.5, 0.2, 0.1)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.txt"
            MODULE.write_yolo(path, boxes)
            self.assertEqual(MODULE.parse_yolo(path), boxes)


if __name__ == "__main__":
    unittest.main()
