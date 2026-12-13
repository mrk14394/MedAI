"""Bounded CPU engineering check on explicitly supplied local images, not accuracy evaluation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from anatomy_gradcam import build_detection_gradcam, render_explanation


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--input", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--conf", type=float, default=0.07)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    checkpoint_hash = digest(args.model)
    model = YOLO(str(args.model))
    rows = []

    def predict(image):
        return model.predict(image, conf=args.conf, iou=.7, imgsz=args.imgsz, rect=False,
                             device="cpu", max_det=300, batch=1, verbose=False)[0]

    for path in args.input:
        image = cv2.imread(str(path))
        if image is None:
            raise ValueError(f"Unreadable input: {path}")
        before = predict(image).boxes.data.detach().clone()
        predictions = [dict(zip(("x1", "y1", "x2", "y2", "confidence", "class_id"), row.tolist())) for row in before]
        flags = [(m.training) for m in model.model.modules()]
        requirements = [p.requires_grad for p in model.model.parameters()]
        explanation = build_detection_gradcam(model, image, predictions, args.imgsz)
        second = build_detection_gradcam(model, image, predictions, args.imgsz)
        after = predict(image).boxes.data.detach().clone()
        torch.testing.assert_close(before, after, rtol=0, atol=0)
        assert flags == [m.training for m in model.model.modules()]
        assert requirements == [p.requires_grad for p in model.model.parameters()]
        assert all(p.grad is None for p in model.model.parameters())
        assert explanation.metadata["status"] == second.metadata["status"]
        if predictions:
            assert explanation.metadata["status"] in {"GENERATED", "EMPTY_MAP"}, explanation.metadata
            assert explanation.metadata["matched_box_iou"] >= .98
            np.testing.assert_allclose(explanation.raw_map, second.raw_map, rtol=0, atol=0)
        else:
            assert explanation.metadata["status"] == "NO_DETECTION"
        metadata = {
            **explanation.metadata, "input_reference": path.name, "input_sha256": digest(path),
            "checkpoint_sha256": checkpoint_hash, "finding_count": len(predictions),
            "detection_before_after_exact": True, "repeat_map_exact": True,
            "model_state_flags_unchanged": True, "parameter_gradients_unmodified": True,
            "model_quality_evidence": False,
        }
        rows.append(metadata)
        (args.output / f"{path.name}.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        assert cv2.imwrite(str(args.output / f"{path.name}.gradcam.png"), render_explanation(image, explanation))
        if explanation.raw_map is not None:
            np.save(args.output / f"{path.name}.gradcam.npy", explanation.raw_map, allow_pickle=False)
        print(json.dumps({"image": path.name, "status": metadata["status"], "elapsed_ms": metadata["elapsed_ms"],
                          "unchanged_detections": True}), flush=True)
    assert digest(args.model) == checkpoint_hash
    report = {"status": "passed_engineering_only", "checkpoint_sha256": checkpoint_hash,
              "checkpoint_unchanged": True, "cases": rows, "clinical_validation": False}
    (args.output / "engineering_verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
