"""Multi-class brain finding assistant for the Medical 5 dataset."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

from tumor_local_assistant_upgraded import (
    CalibrationConfig,
    HeatmapConfig,
    HeatmapQuality,
    PerformanceConfig,
    PostprocessConfig,
    RiskConfig,
    WorkflowConfig,
    YOLO,
    SHARED_ROOT,
    TUMOR_ROOT,
    annotate_image,
    build_compact_heatmap,
    build_clinical_summary,
    build_scan_session,
    calibrate_predictions,
    classify_risk,
    compute_metrics,
    confidence_to_percent,
    cv2,
    evaluate_heatmap_quality,
    export_yolo_to_onnx,
    image_files,
    image_level_summary,
    load_ground_truth,
    make_logger,
    make_stability_predictor,
    np,
    optimize_cpu_runtime,
    pd as _pd,
    postprocess_predictions,
    prediction_rows,
    render_raw_heatmap,
    run_local_inference,
    write_json,
)


CLASS_NAMES = {
    0: "Brain SOL For assessment",
    1: "Craniopharyngioma",
    2: "Extradural-hemorrhage",
    3: "Intraparenchymal-hemorrhage",
    4: "Intraventricular-hemorrhage",
    5: "Meningioma",
    6: "Subarachnoid hemorrhage",
    7: "Subdural-hemorrhage",
}


@dataclass(frozen=True)
class PipelineConfig:
    model_path: str = str(SHARED_ROOT / "runs/detect/medical5_yolo11n_clinical/weights/best.pt")
    input_folder: str = str(TUMOR_ROOT / "inputs/brain_images")
    output_folder: str = str(TUMOR_ROOT / "outputs/medical5_results")
    output_file: str = str(TUMOR_ROOT / "outputs/medical5_results/Medical5_Local_Report.xlsx")
    metrics_file: str = str(TUMOR_ROOT / "outputs/medical5_results/Medical5_Local_Metrics.json")
    config_file: str = str(TUMOR_ROOT / "medical5_local_assistant_config.json")
    ground_truth_file: Optional[str] = None
    conf: float = 0.10
    iou: float = 0.70
    imgsz: int = 640
    device: str = "cpu"
    risk: RiskConfig = RiskConfig()
    postprocess: PostprocessConfig = PostprocessConfig()
    calibration: CalibrationConfig = CalibrationConfig()
    heatmap: HeatmapConfig = HeatmapConfig()
    performance: PerformanceConfig = PerformanceConfig(max_dimension=896)
    workflow: WorkflowConfig = WorkflowConfig(patient_id="MEDICAL5-DEMO")


def load_runtime_config(base: PipelineConfig) -> PipelineConfig:
    config_path = Path(base.config_file)
    if not config_path.exists():
        return base
    with config_path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    merged = asdict(base)
    merged.update({k: v for k, v in raw.items() if k not in {"risk", "postprocess", "calibration", "heatmap", "performance", "workflow"}})
    merged["risk"] = RiskConfig(**{**asdict(base.risk), **raw.get("risk", {})})
    merged["postprocess"] = PostprocessConfig(**{**asdict(base.postprocess), **raw.get("postprocess", {})})
    merged["calibration"] = CalibrationConfig(**{**asdict(base.calibration), **raw.get("calibration", {})})
    merged["heatmap"] = HeatmapConfig(**{**asdict(base.heatmap), **raw.get("heatmap", {})})
    merged["performance"] = PerformanceConfig(**{**asdict(base.performance), **raw.get("performance", {})})
    merged["workflow"] = WorkflowConfig(**{**asdict(base.workflow), **raw.get("workflow", {})})
    return PipelineConfig(**merged)


def medical5_prediction_rows(filename, predictions, config, quality, patient_id, timestamp, image_shape):
    if not predictions:
        return [
            build_clinical_summary(
                finding_text="No AI-assisted intracranial finding",
                location_text="No model region highlighted",
                confidence_pct=0.0,
                attention_label=quality.stability_label,
                attention_score=quality.stability_score,
                risk_level="NONE",
                review_needed=True,
                next_step=config.workflow.suggested_next_step,
                filename=filename,
                patient_id=patient_id,
                timestamp=timestamp,
            )
        ]

    rows = []
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        class_name = CLASS_NAMES.get(int(pred.get("class", 0)), "Brain finding")
        rows.append(
            build_clinical_summary(
                finding_text=f"Possible {class_name}",
                location_text=f"Intracranial region near ({round(float(pred['x']), 1)}, {round(float(pred['y']), 1)})",
                confidence_pct=conf_pct,
                attention_label=quality.stability_label,
                attention_score=quality.stability_score,
                risk_level=risk_level,
                review_needed=True,
                next_step=config.workflow.suggested_next_step,
                filename=filename,
                patient_id=patient_id,
                timestamp=timestamp,
            )
        )
        rows[-1]["predicted_class"] = class_name
    return rows


def run_pipeline(config: PipelineConfig) -> None:
    optimize_cpu_runtime()
    session = build_scan_session(config.output_folder, config.workflow.patient_id, config.workflow.enable_scan_history)
    log, log_file = make_logger(session["log_dir"])

    log("=== SETUP ===")
    log("Starting Medical 5 Assistant")
    log(f"Log file: {log_file}")
    log(f"Model path: {config.model_path}")

    try:
        model = YOLO(config.model_path)
    except Exception as exc:
        log(f"[ERROR] Model loading failed: {exc}")
        return

    if config.performance.export_onnx_on_demand:
        onnx_target = config.performance.onnx_path or str(Path(config.model_path).with_suffix(".onnx"))
        export_yolo_to_onnx(YOLO, config.model_path, onnx_target, config.imgsz, log, quantize=config.performance.quantize_onnx)

    files = image_files(config.input_folder)
    if not files:
        log(f"[WARN] No images found. Put brain images in: {config.input_folder}")
        return

    detail_rows = []
    image_rows = []
    stability_predictor = make_stability_predictor(model, config)

    for index, filename in enumerate(files, start=1):
        log(f"=== IMAGE {index}/{len(files)} : {filename} ===")
        image_path = Path(config.input_folder) / filename
        image = cv2.imread(str(image_path))
        if image is None:
            log(f"[WARN] Unreadable image skipped: {filename}")
            continue

        predictions, _meta = run_local_inference(model, image, config, log)
        predictions = postprocess_predictions(predictions, config.postprocess, log)
        predictions = calibrate_predictions(predictions, config.calibration, log)
        heatmap = build_compact_heatmap(image.shape, predictions, config.heatmap)
        quality = evaluate_heatmap_quality(image, heatmap, stability_predictor, config.heatmap)
        annotated, heatmap_overlay, raw_heatmap = annotate_image(image, predictions, config, quality, heatmap)

        out_image = Path(session["session_root"]) / filename
        out_heatmap = Path(session["heatmap_dir"]) / filename
        out_raw_heatmap = Path(session["raw_heatmap_dir"]) / filename
        cv2.imwrite(str(out_image), annotated)
        cv2.imwrite(str(out_heatmap), heatmap_overlay)
        if config.performance.save_raw_heatmap:
            cv2.imwrite(str(out_raw_heatmap), render_raw_heatmap(heatmap))

        detail_rows.extend(medical5_prediction_rows(filename, predictions, config, quality, session["patient_id"], session["timestamp"], image.shape))
        summary = image_level_summary(filename, predictions, config, quality, session["patient_id"], session["timestamp"])
        if predictions:
            summary["top_class"] = CLASS_NAMES.get(int(predictions[0].get("class", 0)), "Brain finding")
        image_rows.append(summary)
        write_json(Path(session["summary_dir"]) / f"{Path(filename).stem}.json", summary)

    detail_df = _pd.DataFrame(detail_rows)
    image_df = _pd.DataFrame(image_rows)
    ground_truth_df = load_ground_truth(config.ground_truth_file)
    metrics = compute_metrics(image_df, ground_truth_df)

    report_path = Path(session["session_root"]) / "Medical5_Local_Report.xlsx"
    with _pd.ExcelWriter(report_path, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="Clinical Findings", index=False)
        image_df.to_excel(writer, sheet_name="Image Summary", index=False)
        _pd.DataFrame([asdict(config)]).to_excel(writer, sheet_name="Config", index=False)
        if metrics:
            _pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)

    if metrics:
        write_json(Path(session["session_root"]) / "Medical5_Local_Metrics.json", metrics)
    log(f"Saved report: {report_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Medical 5 multi-class AI-assisted inference.")
    parser.add_argument("--input", default=str(TUMOR_ROOT / "inputs/brain_images"))
    parser.add_argument("--output", default=str(TUMOR_ROOT / "outputs/medical5_results"))
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/medical5_yolo11n_clinical/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ground-truth", default=None)
    parser.add_argument("--config", default=str(TUMOR_ROOT / "medical5_local_assistant_config.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    base_config = PipelineConfig(
        model_path=args.model,
        input_folder=args.input,
        output_folder=args.output,
        output_file=str(Path(args.output) / "Medical5_Local_Report.xlsx"),
        metrics_file=str(Path(args.output) / "Medical5_Local_Metrics.json"),
        ground_truth_file=args.ground_truth,
        conf=args.conf,
        iou=args.iou,
        imgsz=args.imgsz,
        device=args.device,
        config_file=args.config,
    )
    config = load_runtime_config(base_config)
    run_pipeline(config)


if __name__ == "__main__":
    main()
