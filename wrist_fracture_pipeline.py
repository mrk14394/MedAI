import base64
import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd
from inference_sdk import InferenceHTTPClient
from medai.core.config import load_json_config
from medai.core.feature_flags import load_feature_flags
from medai.core.pipeline_hooks import run_plugin_hooks
from medai.core.schemas import DetectionBox
from medai.plugins.registry import PluginRegistry
from medai.plugins.wrist_plugins import WristCalibrationPlugin, WristPostprocessPlugin


@dataclass(frozen=True)
class RiskConfig:
    high_threshold: float = 60.0
    medium_threshold: float = 40.0
    low_threshold: float = 0.01


@dataclass(frozen=True)
class PipelineConfig:
    api_url: str = "https://detect.roboflow.com"
    api_key: str = "DAxVZJ5aCHngmVKdueLo"
    input_folder: str = "./wrist_images"
    output_folder: str = "./wrist_results"
    heatmap_folder: str = "./wrist_results/heatmaps"
    workflow_id: str = "detect-count-and-visualize"
    workspace_name: str = "pasudes-workspace"
    output_file: str = "Wrist_Fracture_Diagnosis_Report.xlsx"
    metrics_file: str = "Wrist_Fracture_Metrics.json"
    config_file: Optional[str] = "./pipeline_config.json"
    ground_truth_file: Optional[str] = None
    risk: RiskConfig = RiskConfig()


RISK_STYLES: Dict[str, Dict[str, object]] = {
    "HIGH": {
        "label": "High-risk = fracture likely",
        "color": (0, 0, 255),
    },
    "MEDIUM": {
        "label": "Medium-risk = suspicious",
        "color": (0, 165, 255),
    },
    "LOW": {
        "label": "Low-risk = uncertain",
        "color": (0, 255, 255),
    },
    "NONE": {
        "label": "No visible fracture risk",
        "color": (0, 255, 0),
    },
}

MEDAI_FEATURES_CONFIG = "./configs/medai_features.json"


def log_section(title: str) -> None:
    print(f"\n=== {title} ===")


def log_info(message: str) -> None:
    print(f"[INFO] {message}")


def log_debug(message: str) -> None:
    print(f"  - {message}")


def log_warning(message: str) -> None:
    print(f"[WARN] {message}")


def log_error(message: str) -> None:
    print(f"[ERROR] {message}")


def ensure_directories(config: PipelineConfig) -> None:
    os.makedirs(config.output_folder, exist_ok=True)
    os.makedirs(config.heatmap_folder, exist_ok=True)


def get_client(config: PipelineConfig) -> InferenceHTTPClient:
    return InferenceHTTPClient(api_url=config.api_url, api_key=config.api_key)


def load_runtime_config() -> PipelineConfig:
    config = PipelineConfig()
    config_path = config.config_file

    if not config_path or not os.path.exists(config_path):
        log_warning("Config file not found. Using default config from code.")
        return config

    with open(config_path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)

    risk_raw = raw.pop("risk", {})
    risk_config = RiskConfig(
        high_threshold=float(risk_raw.get("high_threshold", config.risk.high_threshold)),
        medium_threshold=float(risk_raw.get("medium_threshold", config.risk.medium_threshold)),
        low_threshold=float(risk_raw.get("low_threshold", config.risk.low_threshold)),
    )

    merged = asdict(config)
    merged.update(raw)
    merged["risk"] = risk_config
    log_info(f"Loaded config from {config_path}")
    return PipelineConfig(**merged)


def image_files(input_folder: str) -> List[str]:
    valid_ext = (".jpg", ".jpeg", ".png", ".bmp")
    return sorted(
        f for f in os.listdir(input_folder) if f.lower().endswith(valid_ext)
    )


def normalize_predictions(output: dict) -> List[dict]:
    predictions_data = output.get("predictions", [])
    if isinstance(predictions_data, dict):
        predictions_data = predictions_data.get("predictions", [])

    return [
        pred
        for pred in predictions_data
        if isinstance(pred, dict) and {"x", "y", "width", "height"}.issubset(pred.keys())
    ]


def prediction_to_detection_box(pred: dict) -> DetectionBox:
    metadata = {
        key: value
        for key, value in pred.items()
        if key not in {"x", "y", "width", "height", "confidence", "class"}
    }
    return DetectionBox(
        x=float(pred["x"]),
        y=float(pred["y"]),
        width=float(pred["width"]),
        height=float(pred["height"]),
        confidence=float(pred.get("confidence", 0.0)),
        label=str(pred.get("class", "fracture")),
        metadata=metadata,
    )


def detection_box_to_prediction(box: DetectionBox) -> dict:
    return {
        "x": box.x,
        "y": box.y,
        "width": box.width,
        "height": box.height,
        "confidence": box.confidence,
        "class": box.label,
        **box.metadata,
    }


def confidence_to_percent(pred: dict) -> float:
    return round(float(pred.get("confidence", 0.0)) * 100.0, 2)


def classify_risk(confidence_pct: float, risk_config: RiskConfig) -> str:
    if confidence_pct >= risk_config.high_threshold:
        return "HIGH"
    if confidence_pct >= risk_config.medium_threshold:
        return "MEDIUM"
    if confidence_pct >= risk_config.low_threshold:
        return "LOW"
    return "NONE"


def box_from_prediction(pred: dict, image_shape: Tuple[int, int, int]) -> Tuple[int, int, int, int]:
    height, width = image_shape[:2]
    x_center, y_center = float(pred["x"]), float(pred["y"])
    box_w, box_h = float(pred["width"]), float(pred["height"])

    x1 = max(0, int(round(x_center - (box_w / 2))))
    y1 = max(0, int(round(y_center - (box_h / 2))))
    x2 = min(width - 1, int(round(x_center + (box_w / 2))))
    y2 = min(height - 1, int(round(y_center + (box_h / 2))))
    return x1, y1, x2, y2


def draw_label(image: np.ndarray, text: str, anchor: Tuple[int, int], color: Tuple[int, int, int]) -> None:
    x, y = anchor
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.55
    thickness = 2
    (text_w, text_h), baseline = cv2.getTextSize(text, font, scale, thickness)

    top_left = (x, max(0, y - text_h - baseline - 10))
    bottom_right = (x + text_w + 10, y)
    cv2.rectangle(image, top_left, bottom_right, color, -1)
    cv2.putText(
        image,
        text,
        (x + 5, y - 6),
        font,
        scale,
        (0, 0, 0),
        thickness,
        cv2.LINE_AA,
    )


def draw_plain_text(
    image: np.ndarray,
    text: str,
    anchor: Tuple[int, int],
    color: Tuple[int, int, int] = (255, 255, 255),
    scale: float = 0.48,
    thickness: int = 1,
    ) -> None:
    cv2.putText(
        image,
        text,
        anchor,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA,
    )


def draw_plain_text_with_shadow(
    image: np.ndarray,
    text: str,
    anchor: Tuple[int, int],
    color: Tuple[int, int, int] = (255, 255, 255),
    scale: float = 0.48,
    thickness: int = 1,
) -> None:
    cv2.putText(
        image,
        text,
        anchor,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        (0, 0, 0),
        max(thickness + 2, 2),
        cv2.LINE_AA,
    )
    draw_plain_text(image, text, anchor, color=color, scale=scale, thickness=thickness)


def add_top_right_uncertain(image: np.ndarray) -> None:
    text = "uncertain"
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.52
    thickness = 1
    margin = 18
    (text_w, text_h), baseline = cv2.getTextSize(text, font, scale, thickness)
    x = max(0, image.shape[1] - text_w - margin)
    y = margin + text_h + baseline
    draw_plain_text_with_shadow(image, text, (x, y), color=(255, 255, 255), scale=scale, thickness=thickness)


def place_text_top_left(image: np.ndarray, text: str, line_index: int, scale: float = 0.48) -> None:
    margin_x = 16
    line_gap = 18
    text_y = 24 + (line_index * line_gap)
    draw_plain_text_with_shadow(
        image,
        text,
        (margin_x, text_y),
        color=(255, 255, 255),
        scale=scale,
        thickness=1,
    )


def build_heatmap(image_shape: Tuple[int, int, int], predictions: List[dict]) -> np.ndarray:
    heat = np.zeros(image_shape[:2], dtype=np.float32)

    for pred in predictions:
        conf = float(pred.get("confidence", 0.0))
        if conf <= 0:
            continue

        x1, y1, x2, y2 = box_from_prediction(pred, image_shape)
        if x2 <= x1 or y2 <= y1:
            continue

        roi_h = y2 - y1 + 1
        roi_w = x2 - x1 + 1
        gaussian_x = cv2.getGaussianKernel(roi_w, max(roi_w / 6, 1))
        gaussian_y = cv2.getGaussianKernel(roi_h, max(roi_h / 6, 1))
        blob = (gaussian_y @ gaussian_x.T).astype(np.float32)
        blob *= conf / max(blob.max(), 1e-6)
        heat[y1 : y2 + 1, x1 : x2 + 1] += blob

    if heat.max() > 0:
        heat = heat / heat.max()

    return heat


def overlay_heatmap(image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.35) -> np.ndarray:
    heat_uint8 = np.uint8(np.clip(heatmap, 0, 1) * 255)
    colored = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)
    return cv2.addWeighted(colored, alpha, image, 1 - alpha, 0)


def aggregate_image_risk(predictions: List[dict], config: PipelineConfig) -> str:
    max_conf = max((confidence_to_percent(pred) for pred in predictions), default=0.0)
    return classify_risk(max_conf, config.risk)


def prepare_prediction_views(predictions: List[dict], config: PipelineConfig) -> Tuple[List[dict], List[dict]]:
    views = []
    drawable = []

    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        view = {
            "raw": pred,
            "confidence_pct": conf_pct,
            "risk_level": risk_level,
        }
        views.append(view)
        if risk_level != "NONE":
            drawable.append(view)

    return views, drawable


def annotate_image(
    image: np.ndarray, predictions: List[dict], config: PipelineConfig
) -> Tuple[np.ndarray, np.ndarray]:
    annotated = image.copy()
    prediction_views, drawable_predictions = prepare_prediction_views(predictions, config)
    low_or_zero_present = any(view["risk_level"] in {"LOW", "NONE"} for view in prediction_views)

    for view in drawable_predictions:
        pred = view["raw"]
        conf_pct = view["confidence_pct"]
        risk_level = view["risk_level"]
        x1, y1, x2, y2 = box_from_prediction(pred, annotated.shape)
        style = RISK_STYLES[risk_level]
        color = style["color"]
        label = f"{style['label']} | {conf_pct:.2f}%"

        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        label_y = max(20, y1 - 6)
        draw_plain_text_with_shadow(
            annotated,
            label,
            (x1, label_y),
            color=(255, 255, 255),
            scale=0.46,
            thickness=1,
        )

    if low_or_zero_present:
        add_top_right_uncertain(annotated)

    image_risk = aggregate_image_risk(predictions, config)
    headline = RISK_STYLES[image_risk]["label"]
    max_conf = max((view["confidence_pct"] for view in prediction_views), default=0.0)
    place_text_top_left(annotated, f"Overall: {headline}", 0)
    place_text_top_left(annotated, f"Output confidence: {max_conf:.2f}%", 1)

    heatmap = build_heatmap(image.shape, predictions)
    heatmap_overlay = overlay_heatmap(annotated, heatmap)
    place_text_top_left(heatmap_overlay, "Heatmap", 2)
    return annotated, heatmap_overlay


def load_image(path: str) -> np.ndarray:
    image = cv2.imread(path)
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return image


def parse_output_image(output: dict) -> Optional[np.ndarray]:
    annotated_node = output.get("output_image")
    img_b64 = None

    if isinstance(annotated_node, dict):
        img_b64 = annotated_node.get("value")
    elif isinstance(annotated_node, str):
        img_b64 = annotated_node

    if not img_b64:
        return None

    try:
        if "," in img_b64:
            img_b64 = img_b64.split(",", 1)[1]
        img_data = base64.b64decode(img_b64)
        nparr = np.frombuffer(img_data, np.uint8)
        return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        return None


def prediction_rows(filename: str, predictions: List[dict], config: PipelineConfig) -> List[dict]:
    rows = []
    prediction_views, drawable_predictions = prepare_prediction_views(predictions, config)
    fracture_count = len(drawable_predictions)

    if not predictions:
        return [
            {
                "Filename": filename,
                "Diagnosis": "No Fracture Detected",
                "Overall Risk": "NONE",
                "Confidence (%)": 0.0,
                "Risk Label": RISK_STYLES["NONE"]["label"],
                "Fracture Count": 0,
                "Location_X": None,
                "Location_Y": None,
            }
        ]

    overall_risk = aggregate_image_risk(predictions, config)
    for view in prediction_views:
        pred = view["raw"]
        conf_pct = view["confidence_pct"]
        risk = view["risk_level"]
        rows.append(
            {
                "Filename": filename,
                "Diagnosis": "FRACTURE DETECTED" if risk != "NONE" else "Uncertain / Not Drawn",
                "Overall Risk": overall_risk,
                "Confidence (%)": conf_pct,
                "Risk Label": RISK_STYLES[risk]["label"],
                "Fracture Count": fracture_count,
                "Location_X": pred.get("x"),
                "Location_Y": pred.get("y"),
            }
        )
    return rows


def image_level_summary(filename: str, predictions: List[dict], config: PipelineConfig) -> dict:
    prediction_views, drawable_predictions = prepare_prediction_views(predictions, config)
    conf_values = [view["confidence_pct"] for view in prediction_views]
    valid_conf_values = [conf for conf in conf_values if conf > 0]
    overall_risk = aggregate_image_risk(predictions, config)
    uncertain_flag = any(view["risk_level"] in {"LOW", "NONE"} for view in prediction_views) if conf_values else False
    return {
        "Filename": filename,
        "Prediction Present": bool(valid_conf_values),
        "Overall Risk": overall_risk,
        "Overall Risk Label": RISK_STYLES[overall_risk]["label"],
        "Max Confidence (%)": round(max(conf_values, default=0.0), 2),
        "Mean Confidence (%)": round(float(np.mean(valid_conf_values)), 2) if valid_conf_values else 0.0,
        "Fracture Count": len(drawable_predictions),
        "Has Uncertain Flag": uncertain_flag,
    }


def load_ground_truth(path: Optional[str]) -> Optional[pd.DataFrame]:
    if not path or not os.path.exists(path):
        if path:
            log_warning(f"Ground truth file not found: {path}")
        return None
    if path.lower().endswith(".csv"):
        return pd.read_csv(path)
    return pd.read_excel(path)


def compute_metrics(image_summary_df: pd.DataFrame, ground_truth_df: Optional[pd.DataFrame]) -> Optional[dict]:
    if ground_truth_df is None or ground_truth_df.empty:
        return None

    required_cols = {"Filename", "Has Fracture GT"}
    if not required_cols.issubset(set(ground_truth_df.columns)):
        raise ValueError("Ground truth file must contain columns: Filename, Has Fracture GT")

    merged = image_summary_df.merge(ground_truth_df[list(required_cols)], on="Filename", how="inner")
    if merged.empty:
        return None

    y_true = merged["Has Fracture GT"].astype(bool)
    y_pred = merged["Prediction Present"].astype(bool)

    tp = int(((y_true == True) & (y_pred == True)).sum())
    tn = int(((y_true == False) & (y_pred == False)).sum())
    fp = int(((y_true == False) & (y_pred == True)).sum())
    fn = int(((y_true == True) & (y_pred == False)).sum())

    recall = tp / (tp + fn) if (tp + fn) else 0.0
    false_negative_rate = fn / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    f1_score = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return {
        "evaluated_images": int(len(merged)),
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "recall": round(recall, 4),
        "false_negative_rate": round(false_negative_rate, 4),
        "precision": round(precision, 4),
        "f1_score": round(f1_score, 4),
    }


def build_confusion_matrix(metrics: Optional[dict]) -> pd.DataFrame:
    if not metrics:
        return pd.DataFrame()

    return pd.DataFrame(
        [
            {"Actual / Predicted": "Fracture GT", "Predicted Fracture": metrics["true_positive"], "Predicted Normal": metrics["false_negative"]},
            {"Actual / Predicted": "Normal GT", "Predicted Fracture": metrics["false_positive"], "Predicted Normal": metrics["true_negative"]},
        ]
    )


def run_pipeline(config: PipelineConfig) -> None:
    log_section("SETUP")
    ensure_directories(config)
    client = get_client(config)
    medai_feature_config = load_json_config(MEDAI_FEATURES_CONFIG)
    flags = load_feature_flags(MEDAI_FEATURES_CONFIG)
    plugin_registry = PluginRegistry()
    plugin_registry.register(WristPostprocessPlugin(flags))
    plugin_registry.register(WristCalibrationPlugin(flags))
    log_debug(f"Input folder: {config.input_folder}")
    log_debug(f"Output folder: {config.output_folder}")
    log_debug(f"Heatmap folder: {config.heatmap_folder}")
    log_debug(
        "Risk thresholds: "
        f"high>={config.risk.high_threshold}%, "
        f"medium>={config.risk.medium_threshold}%, "
        f"low>={config.risk.low_threshold}%"
    )
    log_info(
        "MedAI features -> "
        f"hard_nms={flags.hard_nms}, "
        f"soft_nms={flags.soft_nms}, "
        f"weighted_box_fusion={flags.weighted_box_fusion}, "
        f"calibration={flags.calibration}, "
        f"debug={flags.debug}"
    )

    detail_rows: List[dict] = []
    image_rows: List[dict] = []
    filenames = image_files(config.input_folder)
    log_info(f"Running workflow: {config.workflow_id}")
    log_info(f"Found {len(filenames)} image(s)")

    if not filenames:
        log_warning("No input images found. Nothing to process.")
        return

    for index, filename in enumerate(filenames, start=1):
        log_section(f"IMAGE {index}/{len(filenames)} : {filename}")
        image_path = os.path.join(config.input_folder, filename)
        try:
            log_debug(f"Loading image: {image_path}")
            original = load_image(image_path)

            log_debug("Calling Roboflow workflow")
            result = client.run_workflow(
                workspace_name=config.workspace_name,
                workflow_id=config.workflow_id,
                images={"image": image_path},
            )
            output = result[0] if isinstance(result, list) else result
            predictions = normalize_predictions(output)
            log_debug(f"Raw predictions kept: {len(predictions)}")

            # Optional MedAI enhancement hook. Falls back to legacy predictions if disabled or if a plugin fails.
            detection_boxes = [prediction_to_detection_box(pred) for pred in predictions]
            enhanced_boxes = run_plugin_hooks(
                payload=detection_boxes,
                registry=plugin_registry,
                pipeline_name="wrist_fracture",
                config={
                    "workflow_id": config.workflow_id,
                    "postprocess": medai_feature_config.get("postprocess", {}),
                    "calibration": medai_feature_config.get("calibration", {}),
                },
                debug=flags.debug,
            )
            predictions = [detection_box_to_prediction(box) for box in enhanced_boxes]
            log_debug(f"Predictions after MedAI hooks: {len(predictions)}")

            annotated, heatmap_overlay = annotate_image(original, predictions, config)

            annotated_path = os.path.join(config.output_folder, filename)
            heatmap_path = os.path.join(config.heatmap_folder, filename)
            cv2.imwrite(annotated_path, annotated)
            cv2.imwrite(heatmap_path, heatmap_overlay)
            log_debug(f"Saved annotated image: {annotated_path}")
            log_debug(f"Saved heatmap image: {heatmap_path}")

            workflow_preview = parse_output_image(output)
            if workflow_preview is not None:
                preview_name = f"{os.path.splitext(filename)[0]}_workflow_preview.jpg"
                preview_path = os.path.join(config.output_folder, preview_name)
                cv2.imwrite(preview_path, workflow_preview)
                log_debug(f"Saved workflow preview: {preview_path}")

            detail_rows.extend(prediction_rows(filename, predictions, config))
            image_summary = image_level_summary(filename, predictions, config)
            image_rows.append(image_summary)

            log_info(
                f"risk={image_summary['Overall Risk']} | "
                f"findings={image_summary['Fracture Count']} | "
                f"max_conf={image_summary['Max Confidence (%)']}% | "
                f"uncertain={image_summary['Has Uncertain Flag']}"
            )
        except Exception as exc:
            log_error(f"Failed on {filename}: {exc}")

    log_section("REPORT")
    detail_df = pd.DataFrame(detail_rows)
    image_df = pd.DataFrame(image_rows)
    ground_truth_df = load_ground_truth(config.ground_truth_file)
    metrics = compute_metrics(image_df, ground_truth_df)
    confusion_df = build_confusion_matrix(metrics)

    with pd.ExcelWriter(config.output_file, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="Detection Details", index=False)
        image_df.to_excel(writer, sheet_name="Image Summary", index=False)

        config_df = pd.DataFrame(
            [
                {"setting": key, "value": value}
                for key, value in asdict(config).items()
                if key != "risk"
            ]
            + [
                {"setting": f"risk.{key}", "value": value}
                for key, value in asdict(config.risk).items()
            ]
        )
        config_df.to_excel(writer, sheet_name="Config", index=False)

        if metrics:
            pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)
            confusion_df.to_excel(writer, sheet_name="Confusion Matrix", index=False)

    if metrics:
        with open(config.metrics_file, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=2)

    log_info(f"Saved report to {config.output_file}")
    log_info(f"Annotated images: {config.output_folder}")
    log_info(f"Heatmaps: {config.heatmap_folder}")
    log_section("METRICS")
    if metrics:
        log_info(f"Metrics JSON: {config.metrics_file}")
        log_info(
            "Priority metrics -> "
            f"Recall: {metrics['recall']}, "
            f"False Negative Rate: {metrics['false_negative_rate']}, "
            f"Precision: {metrics['precision']}, "
            f"F1-score: {metrics['f1_score']}"
        )
    else:
        log_warning("Metrics skipped: add a ground truth file with columns [Filename, Has Fracture GT].")


if __name__ == "__main__":
    run_pipeline(load_runtime_config())
