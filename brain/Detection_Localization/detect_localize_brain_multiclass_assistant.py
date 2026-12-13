"""Multi-class brain multiclass assistant for the MRI dataset."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Optional

SCRIPT_DIR = Path(__file__).resolve().parent
BRAIN_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = BRAIN_ROOT.parent
SHARED_ROOT = MEDAI_ROOT / "shared"
EXPECTED_PYTHON = Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"


def relaunch_with_expected_python() -> None:
    if os.environ.get("MEDAI_BOOTSTRAPPED") == "1":
        return
    if sys.version_info[:2] == (3, 12):
        return
    if not EXPECTED_PYTHON.exists():
        return
    os.environ["MEDAI_BOOTSTRAPPED"] = "1"
    subprocess.run([str(EXPECTED_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]], check=False)
    raise SystemExit


relaunch_with_expected_python()

if str(SHARED_ROOT) not in sys.path:
    sys.path.insert(0, str(SHARED_ROOT))

PYDEPS = SHARED_ROOT / "pydeps"
PYDEPS_CUDA = SHARED_ROOT / "pydeps_cuda"

def add_optional_dependency_path(path: Path) -> None:
    """Append optional local dependency folders without shadowing bundled packages."""
    try:
        if path.exists() and str(path) not in sys.path:
            sys.path.append(str(path))
    except OSError:
        # Keep runtime resilient on locked or compressed Windows folders.
        pass


add_optional_dependency_path(PYDEPS)
add_optional_dependency_path(PYDEPS_CUDA)

from model_registry import registry as _model_registry
_ACTIVE_ROLE = "brain_detection_multiclass"

from medai_extensions.gradcam_tools import build_explainability_heatmap
from medai_extensions.input_guard_tools import DomainGuardConfig, analyze_brain_input_domain, should_suppress_predictions
from medai_extensions.anatomical_guard_tools import AnatomicalGuardConfig, filter_intracranial_predictions
from brain_local_assistant_upgraded import (
    CalibrationConfig,
    HeatmapConfig,
    HeatmapQuality,
    PerformanceConfig,
    PostprocessConfig,
    RiskConfig,
    WorkflowConfig,
    YOLO,
    SHARED_ROOT,
    BRAIN_ROOT,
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
    optimize_cpu_runtime,
    pd as _pd,
    postprocess_predictions,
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
class ReviewRuleConfig:
    review_on_no_finding: bool = False
    review_on_low_confidence: bool = True
    low_confidence_threshold: float = 70.0
    review_on_multiple_findings: bool = True
    multiple_finding_threshold: int = 2


@dataclass(frozen=True)
class DomainGuardRuntimeConfig(DomainGuardConfig):
    pass


@dataclass(frozen=True)
class AnatomicalGuardRuntimeConfig(AnatomicalGuardConfig):
    pass


@dataclass(frozen=True)
class ModelSelectorConfig:
    mode: str = "pt"
    pt_path: str = str(_model_registry.model_path(_ACTIVE_ROLE))
    onnx_path: str = str(_model_registry.model_path(_ACTIVE_ROLE).with_suffix(".onnx"))
    onnx_int8_path: str = str(_model_registry.model_path(_ACTIVE_ROLE).parent / "best_int8.onnx")


@dataclass(frozen=True)
class PipelineConfig:
    model_path: str = str(_model_registry.model_path(_ACTIVE_ROLE))
    input_folder: str = str(BRAIN_ROOT / "inputs/brain_images")
    output_folder: str = str(BRAIN_ROOT / "outputs/medical5_results")
    output_file: str = str(BRAIN_ROOT / "outputs/medical5_results/Medical5_Local_Report.xlsx")
    metrics_file: str = str(BRAIN_ROOT / "outputs/medical5_results/Medical5_Local_Metrics.json")
    config_file: str = str(BRAIN_ROOT / "brain_multiclass_local_assistant_config.json")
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
    review_rules: ReviewRuleConfig = ReviewRuleConfig()
    domain_guard: DomainGuardRuntimeConfig = DomainGuardRuntimeConfig()
    anatomical_guard: AnatomicalGuardRuntimeConfig = AnatomicalGuardRuntimeConfig()
    model_selector: ModelSelectorConfig = ModelSelectorConfig()


def load_runtime_config(base: PipelineConfig) -> PipelineConfig:
    config_path = Path(base.config_file)
    if not config_path.exists():
        return base
    with config_path.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    merged = asdict(base)
    merged.update({
        k: v
        for k, v in raw.items()
        if k not in {
            "risk",
            "postprocess",
            "calibration",
            "heatmap",
            "performance",
            "workflow",
            "review_rules",
            "domain_guard",
            "anatomical_guard",
            "model_selector",
        }
        and not k.startswith("_")
    })
    merged["risk"] = RiskConfig(**{**asdict(base.risk), **raw.get("risk", {})})
    merged["postprocess"] = PostprocessConfig(**{**asdict(base.postprocess), **raw.get("postprocess", {})})
    merged["calibration"] = CalibrationConfig(**{**asdict(base.calibration), **raw.get("calibration", {})})
    merged["heatmap"] = HeatmapConfig(**{**asdict(base.heatmap), **raw.get("heatmap", {})})
    merged["performance"] = PerformanceConfig(**{**asdict(base.performance), **raw.get("performance", {})})
    merged["workflow"] = WorkflowConfig(**{**asdict(base.workflow), **raw.get("workflow", {})})
    merged["review_rules"] = ReviewRuleConfig(**{**asdict(base.review_rules), **raw.get("review_rules", {})})
    merged["domain_guard"] = DomainGuardRuntimeConfig(**{**asdict(base.domain_guard), **raw.get("domain_guard", {})})
    merged["anatomical_guard"] = AnatomicalGuardRuntimeConfig(**{**asdict(base.anatomical_guard), **raw.get("anatomical_guard", {})})
    _raw_sel = {k: v for k, v in raw.get("model_selector", {}).items() if not k.startswith("_")}
    merged["model_selector"] = ModelSelectorConfig(**{**asdict(base.model_selector), **_raw_sel})
    return PipelineConfig(**merged)


def resolve_selected_model_path(config: PipelineConfig) -> str:
    mode = (config.model_selector.mode or "pt").strip().lower()
    if config.performance.prefer_onnx and mode == "pt":
        mode = "onnx_int8" if Path(config.model_selector.onnx_int8_path).exists() else "onnx"

    candidates = {
        "pt": config.model_selector.pt_path,
        "onnx": config.model_selector.onnx_path,
        "onnx_int8": config.model_selector.onnx_int8_path,
    }

    selected = candidates.get(mode, config.model_path)
    fallback_chain = [
        selected,
        config.model_path,
        config.model_selector.pt_path,
        config.model_selector.onnx_int8_path,
        config.model_selector.onnx_path,
    ]

    for candidate in fallback_chain:
        if candidate and Path(candidate).exists():
            return str(Path(candidate))
    return config.model_path


def resolve_model_backend_label(model_path: str) -> str:
    suffix = Path(model_path).suffix.lower()
    if suffix == ".onnx":
        return "onnx"
    return "pytorch"


def build_review_decision(predictions: list[dict], quality: HeatmapQuality, config: PipelineConfig) -> tuple[bool, str]:
    reasons: list[str] = []
    max_conf = max((confidence_to_percent(pred) for pred in predictions), default=0.0)

    if predictions and config.workflow.review_on_any_finding:
        reasons.append("finding_detected")
    if predictions and config.review_rules.review_on_low_confidence and max_conf < config.review_rules.low_confidence_threshold:
        reasons.append("low_confidence_finding")
    if config.review_rules.review_on_multiple_findings and len(predictions) >= config.review_rules.multiple_finding_threshold:
        reasons.append("multiple_findings")
    if config.workflow.review_on_unstable_attention and quality.stability_label == "ATTENTION UNSTABLE":
        reasons.append("attention_unstable")
    if not predictions and config.review_rules.review_on_no_finding:
        reasons.append("no_finding_manual_check")

    review_needed = bool(reasons)
    review_reason = ", ".join(reasons) if reasons else "routine_clinician_review"
    return review_needed, review_reason


def medical5_prediction_rows(
    filename: str,
    predictions: list[dict],
    config: PipelineConfig,
    quality: HeatmapQuality,
    patient_id: str,
    timestamp: str,
    review_needed: bool,
    review_reason: str,
    explainability_requested: str,
    explainability_used: str,
    explainability_warning: str,
) -> list[dict]:
    if not predictions:
        row = build_clinical_summary(
            finding_text="No AI-assisted intracranial finding",
            location_text="No model region highlighted",
            confidence_pct=0.0,
            attention_label=quality.stability_label,
            attention_score=quality.stability_score,
            risk_level="NONE",
            review_needed=review_needed,
            next_step=config.workflow.suggested_next_step,
            filename=filename,
            patient_id=patient_id,
            timestamp=timestamp,
        )
        row["review_reason"] = review_reason
        row["predicted_class"] = "None"
        row["explainability_requested"] = explainability_requested
        row["explainability_used"] = explainability_used
        row["explainability_warning"] = explainability_warning
        return [row]

    rows = []
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        class_name = CLASS_NAMES.get(int(pred.get("class", 0)), "Brain finding")
        row = build_clinical_summary(
            finding_text=f"Possible {class_name}",
            location_text=f"Intracranial region near ({round(float(pred['x']), 1)}, {round(float(pred['y']), 1)})",
            confidence_pct=conf_pct,
            attention_label=quality.stability_label,
            attention_score=quality.stability_score,
            risk_level=risk_level,
            review_needed=review_needed,
            next_step=config.workflow.suggested_next_step,
            filename=filename,
            patient_id=patient_id,
            timestamp=timestamp,
        )
        row["predicted_class"] = class_name
        row["review_reason"] = review_reason
        row["explainability_requested"] = explainability_requested
        row["explainability_used"] = explainability_used
        row["explainability_warning"] = explainability_warning
        rows.append(row)
    return rows


def run_pipeline(config: PipelineConfig) -> None:
    optimize_cpu_runtime()
    session = build_scan_session(config.output_folder, config.workflow.patient_id, config.workflow.enable_scan_history)
    log, log_file = make_logger(session["log_dir"])

    log("=== SETUP ===")
    log("Starting Medical 5 Assistant")
    log(f"Log file: {log_file}")
    log(f"Explainability requested: {config.heatmap.explainability_mode}")
    log(f"Model path: {config.model_path}")
    log(f"Model backend: {resolve_model_backend_label(config.model_path)}")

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
        predictions, anatomical_guard = filter_intracranial_predictions(image, predictions, config.anatomical_guard)
        if anatomical_guard.removed_count > 0:
            log(f"[ANATOMICAL_GUARD] removed={anatomical_guard.removed_count} | kept={anatomical_guard.kept_count} | reasons={','.join(anatomical_guard.reasons)}")
        domain_guard = analyze_brain_input_domain(image, config.domain_guard)
        max_conf_before_guard = max((confidence_to_percent(pred) for pred in predictions), default=0.0)
        domain_guard_suppressed = should_suppress_predictions(domain_guard, max_conf_before_guard, config.domain_guard)
        if domain_guard.flagged:
            log(
                f"[INPUT_GUARD] flag=YES | reasons={','.join(domain_guard.reasons)} | "
                f"colorfulness={domain_guard.colorfulness} | sat_mean={domain_guard.mean_saturation} | "
                f"sat_ratio={domain_guard.high_saturation_ratio}"
            )
        if domain_guard_suppressed:
            log('[INPUT_GUARD] low-confidence finding suppressed due to domain mismatch')
            predictions = []
        explainability = build_explainability_heatmap(
            config.heatmap.explainability_mode,
            lambda: build_compact_heatmap(image.shape, predictions, config.heatmap),
            model=model,
            image=image,
            predictions=predictions,
            heatmap_config=config.heatmap,
            performance_config=config.performance,
            model_backend=resolve_model_backend_label(config.model_path),
        )
        heatmap = explainability.heatmap
        explainability_used = explainability.mode_used
        if explainability.warning:
            log(f"[WARN] {explainability.warning}")
        quality = evaluate_heatmap_quality(image, heatmap, stability_predictor, config.heatmap)
        review_needed, review_reason = build_review_decision(predictions, quality, config)
        if domain_guard.flagged:
            review_needed = True
            suffix = "domain_shift_suspected"
            review_reason = f"{review_reason}, {suffix}" if review_reason else suffix
        annotated, heatmap_overlay, raw_heatmap = annotate_image(image, predictions, config, quality, heatmap)

        out_image = Path(session["session_root"]) / filename
        out_heatmap = Path(session["heatmap_dir"]) / filename
        out_raw_heatmap = Path(session["raw_heatmap_dir"]) / filename
        cv2.imwrite(str(out_image), annotated)
        cv2.imwrite(str(out_heatmap), heatmap_overlay)
        if config.performance.save_raw_heatmap:
            cv2.imwrite(str(out_raw_heatmap), render_raw_heatmap(heatmap))

        detail_rows.extend(
            medical5_prediction_rows(
                filename,
                predictions,
                config,
                quality,
                session["patient_id"],
                session["timestamp"],
                review_needed,
                review_reason,
                config.heatmap.explainability_mode,
                explainability_used,
                explainability.warning or "",
            )
        )
        summary = image_level_summary(filename, predictions, config, quality, session["patient_id"], session["timestamp"])
        summary["explainability_requested"] = config.heatmap.explainability_mode
        summary["explainability_used"] = explainability_used
        summary["explainability_warning"] = explainability.warning or ""
        summary["review_needed"] = "YES" if review_needed else "NO"
        summary["anatomical_guard_removed_count"] = anatomical_guard.removed_count
        summary["anatomical_guard_kept_count"] = anatomical_guard.kept_count
        summary["anatomical_guard_reasons"] = ", ".join(anatomical_guard.reasons)
        summary["domain_guard_flagged"] = domain_guard.flagged
        summary["domain_guard_reasons"] = ", ".join(domain_guard.reasons)
        summary["domain_guard_colorfulness"] = domain_guard.colorfulness
        summary["domain_guard_mean_saturation"] = domain_guard.mean_saturation
        summary["domain_guard_high_saturation_ratio"] = domain_guard.high_saturation_ratio
        summary["review_reason"] = review_reason
        summary["model_backend"] = resolve_model_backend_label(config.model_path)
        if predictions:
            summary["top_class"] = CLASS_NAMES.get(int(predictions[0].get("class", 0)), "Brain finding")
        image_rows.append(summary)
        write_json(Path(session["summary_dir"]) / f"{Path(filename).stem}.json", summary)

        log(
            f"[REVIEW] flag={'YES' if review_needed else 'NO'} | reason={review_reason} | "
            f"attention={quality.stability_label} | explainability={config.heatmap.explainability_mode}->{explainability_used}"
        )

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
    parser.add_argument("--input", default=str(BRAIN_ROOT / "inputs/brain_images"))
    parser.add_argument("--output", default=str(BRAIN_ROOT / "outputs/medical5_results"))
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/medical5_yolo11n_clinical/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--ground-truth", default=None)
    parser.add_argument("--config", default=str(BRAIN_ROOT / "medical5_local_assistant_config.json"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    default_model_arg = str(SHARED_ROOT / "runs/detect/medical5_yolo11n_clinical/weights/best.pt")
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
    if args.model and Path(args.model).exists() and str(Path(args.model)) != default_model_arg:
        config = replace(config, model_path=str(Path(args.model)))
    else:
        config = replace(config, model_path=resolve_selected_model_path(config))
    run_pipeline(config)


if __name__ == "__main__":
    main()
