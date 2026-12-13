"""Build a crop dataset from Brain_Baseline-5 detector + stage-2 classifier outputs."""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"
DETECTION_SCRIPT = BRAIN_ROOT / "Detection_Localization" / "detect_localize_classify_brain_assistant_baseline5.py"
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    os.execv(str(EXPECTED_PYTHON), [str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])


def add_optional_dependency_path(path: Path) -> None:
    try:
        if path.exists() and str(path) not in sys.path:
            sys.path.append(str(path))
    except OSError:
        pass


relaunch_with_expected_python()
add_optional_dependency_path(SHARED_ROOT / "pydeps")
add_optional_dependency_path(SHARED_ROOT / "pydeps_cuda")

import cv2


def load_detection_module():
    spec = importlib.util.spec_from_file_location("brain_combined_baseline5", DETECTION_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def crop_with_margin(image, box, margin_ratio: float):
    x1, y1, x2, y2 = box
    h, w = image.shape[:2]
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    mx = int(round(bw * margin_ratio))
    my = int(round(bh * margin_ratio))
    cx1 = max(0, x1 - mx)
    cy1 = max(0, y1 - my)
    cx2 = min(w, x2 + mx)
    cy2 = min(h, y2 + my)
    return image[cy1:cy2, cx1:cx2].copy(), (cx1, cy1, cx2, cy2)


def main():
    parser = argparse.ArgumentParser(description="Build classifier crop dataset from Brain_Baseline-5 outputs.")
    parser.add_argument("--config", default=str(BRAIN_ROOT / "brain_baseline5_combined_assistant_config.json"))
    parser.add_argument("--output-root", default=str(BRAIN_ROOT / "outputs" / "classifier_crop_dataset_baseline5"))
    parser.add_argument("--limit", type=int, default=0, help="Optional number of images to process.")
    args = parser.parse_args()

    medai = load_detection_module()
    base = medai.PipelineConfig(config_file=args.config)
    config = medai.load_runtime_config(base)

    output_root = Path(args.output_root)
    if output_root.exists():
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    support_root = output_root / "detector_positive_classifier_support"
    conflict_root = output_root / "detector_positive_classifier_conflict"
    uncertain_root = output_root / "detector_positive_classifier_uncertain"
    preview_root = output_root / "preview_overlays"
    for path in (support_root, conflict_root, uncertain_root, preview_root):
        path.mkdir(parents=True, exist_ok=True)

    model = medai.YOLO(config.model_path)
    stage2_classifier = None
    if config.stage2_classifier.enabled and Path(config.stage2_classifier.model_path).exists():
        stage2_classifier = medai.load_brain_classifier(
            config.stage2_classifier.model_path,
            config.stage2_classifier.device,
        )

    files = medai.image_files(config.input_folder)
    if args.limit > 0:
        files = files[: args.limit]

    manifest_rows = []
    summary = {
        "processed_images": 0,
        "positive_detections": 0,
        "support_crops": 0,
        "conflict_crops": 0,
        "uncertain_crops": 0,
        "classes": {},
        "conflicts": {},
    }

    for idx, filename in enumerate(files, start=1):
        image_path = Path(config.input_folder) / filename
        image = cv2.imread(str(image_path))
        if image is None:
            continue

        predictions, _meta = medai.run_local_inference(model, image, config, lambda _m: None)
        predictions = medai.postprocess_predictions(predictions, config.postprocess, lambda _m: None)
        predictions = medai.calibrate_predictions(predictions, config.calibration, lambda _m: None)
        predictions, _anatomical = medai.filter_intracranial_predictions(image, predictions, config.anatomical_guard)
        predictions = medai.apply_single_lesion_prior(predictions, config.anatomical_guard, lambda _m: None)
        domain_result = medai.analyze_brain_input_domain(image, config.domain_guard)
        max_conf_pct = max((medai.confidence_to_percent(pred) for pred in predictions), default=0.0)
        if domain_result.flagged and medai.should_suppress_predictions(domain_result, max_conf_pct, config.domain_guard):
            predictions = []

        stage2_results = []
        for pred_index, pred in enumerate(predictions, start=1):
            x1, y1, x2, y2 = medai.box_from_prediction(pred, image.shape)
            stage2 = {}
            if stage2_classifier is not None:
                stage2 = medai.classify_detection_crop(
                    stage2_classifier,
                    image,
                    (x1, y1, x2, y2),
                    medai.confidence_to_percent(pred),
                    config.stage2_classifier,
                    None,
                )
            support = medai.resolve_stage2_support(stage2)
            stage2["classifier_conflict_flag"] = support["conflict_flag"]
            stage2["classifier_conflict_reason"] = support["conflict_reason"]
            stage2["classifier_display_label"] = support["display_label"]
            stage2_results.append(stage2)

            crop, expanded_box = crop_with_margin(image, (x1, y1, x2, y2), config.stage2_classifier.crop_margin_ratio)
            if crop.size == 0:
                continue

            stem = Path(filename).stem
            detector_conf = medai.confidence_to_percent(pred)
            cls_name = (stage2.get("classifier_predicted_class") or "").strip().lower()
            cls_conf = float(stage2.get("classifier_confidence_percent", 0.0) or 0.0)
            conflict_reason = support["conflict_reason"] or ""

            if support["conflict_flag"]:
                if conflict_reason == "classifier_low_confidence":
                    target_dir = uncertain_root / (cls_name or "blank")
                    summary["uncertain_crops"] += 1
                else:
                    target_dir = conflict_root / (conflict_reason or "other_conflict")
                    summary["conflict_crops"] += 1
                summary["conflicts"][conflict_reason or "uncertain"] = summary["conflicts"].get(conflict_reason or "uncertain", 0) + 1
            else:
                target_dir = support_root / cls_name
                summary["support_crops"] += 1
                summary["classes"][cls_name] = summary["classes"].get(cls_name, 0) + 1

            target_dir.mkdir(parents=True, exist_ok=True)
            out_name = f"{stem}_det{pred_index}_{cls_name or 'unknown'}_{detector_conf:.1f}_{cls_conf:.1f}.png"
            out_path = target_dir / out_name
            cv2.imwrite(str(out_path), crop)

            manifest_rows.append(
                {
                    "filename": filename,
                    "det_index": pred_index,
                    "detector_confidence_percent": round(detector_conf, 2),
                    "detector_class_id": pred.get("class", ""),
                    "box_x1": x1,
                    "box_y1": y1,
                    "box_x2": x2,
                    "box_y2": y2,
                    "crop_x1": expanded_box[0],
                    "crop_y1": expanded_box[1],
                    "crop_x2": expanded_box[2],
                    "crop_y2": expanded_box[3],
                    "classifier_predicted_class": cls_name,
                    "classifier_confidence_percent": round(cls_conf, 2),
                    "classifier_display_label": support["display_label"],
                    "classifier_conflict_flag": support["conflict_flag"],
                    "classifier_conflict_reason": conflict_reason,
                    "saved_crop_path": str(out_path),
                }
            )

        if predictions:
            heatmap = medai.build_compact_heatmap(image.shape, predictions, config.heatmap)
            quality = medai.evaluate_heatmap_quality(image, heatmap, medai.make_stability_predictor(model, config), config.heatmap)
            annotated, _overlay, _raw = medai.annotate_image(image, predictions, config, quality, heatmap, stage2_results=stage2_results)
            cv2.imwrite(str(preview_root / filename), annotated)
            summary["positive_detections"] += len(predictions)

        summary["processed_images"] += 1

    manifest_path = output_root / "crop_manifest.csv"
    if manifest_rows:
        with manifest_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(manifest_rows[0].keys()))
            writer.writeheader()
            writer.writerows(manifest_rows)
    else:
        manifest_path.write_text("", encoding="utf-8")

    summary["generated_at"] = datetime.now().isoformat(timespec="seconds")
    summary["source_detector_model"] = config.model_path
    summary["source_classifier_model"] = config.stage2_classifier.model_path
    summary["source_input_folder"] = config.input_folder
    summary["manifest_path"] = str(manifest_path)
    (output_root / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
