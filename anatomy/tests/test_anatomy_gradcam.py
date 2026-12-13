from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from anatomy_gradcam import (
    Explanation, build_detection_gradcam, heatmap_settings, letterbox_geometry,
    match_detection, positive_gradcam, render_explanation, unletterbox_map,
)
from ultralytics.data.augment import LetterBox
from ultralytics.utils.ops import scale_boxes, xywh2xyxy


class Detect(torch.nn.Module):
    """Tiny exact-score fixture; no pretrained checkpoint needed for unit tests."""
    def __init__(self):
        super().__init__()
        self.cv3 = torch.nn.ModuleList([torch.nn.Conv2d(2, 2, 1, bias=False)])
        self.f = [0]
        self.end2end = False
        self.export = False
        with torch.no_grad():
            self.cv3[0].weight[0].fill_(0.5)
            self.cv3[0].weight[1].fill_(-0.5)

    def forward(self, features):
        logits = self.cv3[0](features[0]).flatten(2)
        h, w = features[0].shape[-2:]
        y, x = torch.meshgrid(torch.arange(h), torch.arange(w), indexing="ij")
        boxes = torch.stack([x * 4 + 2, y * 4 + 2, torch.full_like(x, 4), torch.full_like(y, 4)])
        boxes = boxes.flatten(1).to(logits).unsqueeze(0)
        return torch.cat([boxes, logits.sigmoid()], dim=1), {"scores": logits}


class TinyDetector(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.model = torch.nn.ModuleList([torch.nn.Conv2d(3, 2, 1, stride=4, bias=False), Detect()])
        with torch.no_grad():
            self.model[0].weight.fill_(0.5)
        self.eval()

    def forward(self, image):
        return self.model[1]([self.model[0](image)])


def fixture(class_id=0, anchor=118):
    detector = TinyDetector()
    image = np.tile(np.arange(64, dtype=np.uint8) * 3, (64, 1))
    image = np.dstack([image] * 3)
    tensor = torch.from_numpy(image.transpose(2, 0, 1).copy()).float().unsqueeze(0) / 255
    with torch.no_grad():
        decoded, _ = detector(tensor)
    box = xywh2xyxy(decoded[0, :4, anchor])
    prediction = dict(zip(("x1", "y1", "x2", "y2"), box.tolist()))
    prediction.update(class_id=class_id, confidence=float(decoded[0, 4 + class_id, anchor]), class_name="fixture")
    return SimpleNamespace(model=detector), image, [prediction]


class AnatomyGradCAMTests(unittest.TestCase):
    def test_default_is_gradcam(self):
        self.assertEqual(heatmap_settings({})["method"], "gradcam")

    def test_invalid_modes_and_alpha_are_not_silently_replaced(self):
        for source in ({"method": "non_gradcam"}, {"overlay_alpha": float("nan")},
                       {"overlay_alpha": 1}, {"target_policy": "all"}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                heatmap_settings({"heatmap": source})

    def test_no_detection_does_not_invent_target(self):
        explanation = build_detection_gradcam(None, np.zeros((32, 32, 3), np.uint8), [], 64)
        self.assertEqual(explanation.metadata["status"], "NO_DETECTION")
        self.assertIsNone(explanation.raw_map)
        self.assertNotIn("target", explanation.metadata)

    def test_disabled_does_not_call_model(self):
        result = build_detection_gradcam(None, None, [{}], 64, {"method": "disabled"})
        self.assertEqual(result.metadata["status"], "DISABLED")

    def test_positive_cam_formula(self):
        activation = torch.tensor([[[[1., 2.], [3., 4.]], [[4., 3.], [2., 1.]]]])
        gradient = torch.stack([torch.ones((2, 2)) * 2, -torch.ones((2, 2))])[None]
        expected = torch.relu(2 * activation[0, 0] - activation[0, 1]).numpy()
        np.testing.assert_array_equal(positive_gradcam(activation, gradient), expected)

    def test_negative_attribution_stays_empty_not_absolute(self):
        result = positive_gradcam(torch.ones((1, 2, 4, 4)), -torch.ones((1, 2, 4, 4)))
        self.assertEqual(float(result.max()), 0)

    def test_nonfinite_gradient_fails(self):
        with self.assertRaises(ValueError):
            positive_gradcam(torch.ones((1, 1, 2, 2)), torch.full((1, 1, 2, 2), float("nan")))

    def test_geometry_matches_letterbox_and_removes_padding(self):
        for height, width in ((37, 61), (61, 37), (64, 64), (67, 19)):
            with self.subTest(shape=(height, width)):
                geometry = letterbox_geometry((height, width, 3), 64)
                image = np.full((height, width, 3), 200, np.uint8)
                processed = LetterBox(new_shape=(64, 64), auto=False, stride=32)(image=image)
                raw = (processed[:, :, 0] == 200).astype(np.float32)
                restored = unletterbox_map(raw, geometry)
                self.assertEqual(restored.shape, (height, width))
                np.testing.assert_allclose(restored, 1)

    def test_matched_anchor_is_not_global_highest_class_score(self):
        model, image, predictions = fixture(anchor=118)
        explanation = build_detection_gradcam(model, image, predictions, 64)
        self.assertEqual(explanation.metadata["status"], "GENERATED", explanation.metadata)
        self.assertEqual(explanation.metadata["matched_anchor_index"], 118)
        self.assertEqual(explanation.metadata["matched_box_iou"], 1)
        self.assertGreater(explanation.metadata["gradient_l1"], 0)
        self.assertFalse(explanation.metadata["box_conditioning"])
        # Attribution outside the target box is retained, not forcibly masked.
        self.assertGreater(float(explanation.normalized_map[:, 45:].sum()), 0)

    def test_wrong_retained_box_fails_without_fallback(self):
        model, image, predictions = fixture()
        predictions[0].update(x1=0, y1=0, x2=64, y2=64)
        result = build_detection_gradcam(model, image, predictions, 64)
        self.assertEqual(result.metadata["status"], "GENERATION_FAILED")
        self.assertFalse(result.metadata["fallback_used"])
        self.assertIsNone(result.normalized_map)

    def test_negative_class_has_empty_map_not_fabricated_hotspot(self):
        model, image, predictions = fixture(class_id=1)
        result = build_detection_gradcam(model, image, predictions, 64)
        self.assertEqual(result.metadata["status"], "EMPTY_MAP")
        self.assertEqual(float(result.raw_map.max()), 0)
        self.assertIsNone(result.normalized_map)

    def test_state_parameter_gradients_and_hooks_unchanged(self):
        model, image, predictions = fixture()
        parameters = list(model.model.parameters())
        for parameter in parameters:
            parameter.grad = torch.ones_like(parameter)
        states = [(p.detach().clone(), p.grad.clone(), p.requires_grad) for p in parameters]
        flags = [m.training for m in model.model.modules()]
        hooks = len(model.model.model[-1]._forward_pre_hooks)
        with torch.inference_mode():
            result = build_detection_gradcam(model, image, predictions, 64)
        self.assertEqual(result.metadata["status"], "GENERATED", result.metadata)
        for parameter, (value, grad, requires_grad) in zip(parameters, states):
            torch.testing.assert_close(parameter, value)
            torch.testing.assert_close(parameter.grad, grad)
            self.assertEqual(parameter.requires_grad, requires_grad)
        self.assertEqual(flags, [m.training for m in model.model.modules()])
        self.assertEqual(hooks, len(model.model.model[-1]._forward_pre_hooks))

    def test_hooks_removed_on_forward_error(self):
        model, image, predictions = fixture()
        def fail(_module, _inputs, _output):
            raise RuntimeError("fixture failure")
        failing_hook = model.model.model[-1].register_forward_hook(fail)
        try:
            result = build_detection_gradcam(model, image, predictions, 64)
            self.assertEqual(result.metadata["status"], "GENERATION_FAILED")
            self.assertEqual(len(model.model.model[-1]._forward_pre_hooks), 0)
        finally:
            failing_hook.remove()

    def test_parameter_sensitivity_not_image_only(self):
        model, image, predictions = fixture()
        first = build_detection_gradcam(model, image, predictions, 64)
        with torch.no_grad():
            model.model.model[-1].cv3[0].weight.zero_()
        predictions[0]["confidence"] = 0.5
        second = build_detection_gradcam(model, image, predictions, 64)
        self.assertEqual(first.metadata["status"], "GENERATED")
        self.assertEqual(second.metadata["status"], "EMPTY_MAP")
        self.assertEqual(second.metadata["gradient_l1"], 0)

    def test_unsupported_head_and_training_state_fail_honestly(self):
        for change in ("end2end", "export", "training"):
            model, image, predictions = fixture()
            if change == "training":
                model.model.train()
            else:
                setattr(model.model.model[-1], change, True)
            result = build_detection_gradcam(model, image, predictions, 64)
            self.assertEqual(result.metadata["status"], "GENERATION_FAILED")
            self.assertIsNone(result.raw_map)

    def test_failed_and_zero_map_overlay_does_not_color_image(self):
        image = np.full((80, 680, 3), 123, np.uint8)
        for status, heat in (("GENERATION_FAILED", None), ("GENERATED", np.zeros((80, 680), np.float32))):
            result = Explanation(None, heat, {"status": status})
            rendered = render_explanation(image, result)
            np.testing.assert_array_equal(rendered[:80], image)

    def test_score_mismatch_rejected(self):
        model, image, predictions = fixture()
        predictions[0]["confidence"] = 0.999
        self.assertEqual(build_detection_gradcam(model, image, predictions, 64).metadata["status"], "GENERATION_FAILED")


if __name__ == "__main__":
    unittest.main()
