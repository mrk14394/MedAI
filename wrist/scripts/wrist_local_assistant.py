import argparse
import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional


# =============================================================================
# Bootstrap
# =============================================================================
SCRIPT_DIR = Path(__file__).resolve().parent
WRIST_ROOT = SCRIPT_DIR.parent
MEDAI_ROOT = WRIST_ROOT.parent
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

PYDEPS = SHARED_ROOT / "pydeps"
PYDEPS_CUDA = SHARED_ROOT / "pydeps_cuda"

# Keep the general scientific stack from pydeps first. pydeps_cuda is only
# prepended briefly before importing Ultralytics/Torch so NumPy/OpenCV do not
# accidentally load the CUDA target-install copy of NumPy.
if PYDEPS.exists():
    sys.path.insert(0, str(PYDEPS))

import cv2
import numpy as np
import pandas as pd

if PYDEPS_CUDA.exists():
    sys.path.insert(0, str(PYDEPS_CUDA))
from ultralytics import YOLO


# =============================================================================
# Configuration
# =============================================================================
@dataclass(frozen=True)
class RiskConfig:
    high_threshold: float = 60.0
    medium_threshold: float = 40.0
    low_threshold: float = 1.0


@dataclass(frozen=True)
class PipelineConfig:
    model_path: str = str(SHARED_ROOT / "runs/detect/runs/detect/wrist_yolo11s_recall_img768/weights/best.pt")
    input_folder: str = str(WRIST_ROOT / "inputs/wrist_images")
    output_folder: str = str(WRIST_ROOT / "outputs/wrist_results")
    heatmap_folder: str = str(WRIST_ROOT / "outputs/wrist_results/heatmaps")
    output_file: str = str(WRIST_ROOT / "outputs/wrist_results/Wrist_Fracture_Local_Report.xlsx")
    metrics_file: str = str(WRIST_ROOT / "outputs/wrist_results/Wrist_Fracture_Local_Metrics.json")
    ground_truth_file: Optional[str] = None
    conf: float = 0.01
    iou: float = 0.70
    imgsz: int = 768
    device: str = "0"
    risk: RiskConfig = RiskConfig()


RISK_STYLES = {
    "HIGH": {"label": "High-risk = fracture likely", "color": (0, 0, 255)},
    "MEDIUM": {"label": "Medium-risk = suspicious", "color": (0, 165, 255)},
    "LOW": {"label": "Low-risk = review needed", "color": (0, 255, 255)},
    "NONE": {"label": "No model finding; clinical review still required", "color": (0, 255, 0)},
}


# =============================================================================
# Logging
# =============================================================================
def make_logger(output_folder: str):
    log_dir = Path(output_folder) / "run_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"wrist_assistant_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

    def log(message: str) -> None:
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}"
        print(line)
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    return log, log_file


# =============================================================================
# Image and Risk Helpers
# =============================================================================
def image_files(input_folder: str) -> list[str]:
    valid_ext = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
    if not os.path.exists(input_folder):
        os.makedirs(input_folder, exist_ok=True)
        return []
    return sorted(f for f in os.listdir(input_folder) if f.lower().endswith(valid_ext))


def confidence_to_percent(pred: dict) -> float:
    return round(float(pred.get("confidence", 0.0)) * 100.0, 2)


def classify_risk(confidence_pct: float, risk: RiskConfig) -> str:
    if confidence_pct >= risk.high_threshold:
        return "HIGH"
    if confidence_pct >= risk.medium_threshold:
        return "MEDIUM"
    if confidence_pct >= risk.low_threshold:
        return "LOW"
    return "NONE"


def box_from_prediction(pred: dict, image_shape: tuple[int, int, int]) -> tuple[int, int, int, int]:
    height, width = image_shape[:2]
    x_center, y_center = float(pred["x"]), float(pred["y"])
    box_w, box_h = float(pred["width"]), float(pred["height"])
    x1 = max(0, int(round(x_center - box_w / 2)))
    y1 = max(0, int(round(y_center - box_h / 2)))
    x2 = min(width - 1, int(round(x_center + box_w / 2)))
    y2 = min(height - 1, int(round(y_center + box_h / 2)))
    return x1, y1, x2, y2


def draw_text_shadow(
    image: np.ndarray,
    text: str,
    anchor: tuple[int, int],
    color: tuple[int, int, int] = (255, 255, 255),
    scale: float = 0.48,
    thickness: int = 1,
) -> None:
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), max(thickness + 2, 2), cv2.LINE_AA)
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def place_text_top_left(image: np.ndarray, text: str, line_index: int, scale: float = 0.48) -> None:
    draw_text_shadow(image, text, (16, 24 + line_index * 18), scale=scale)


def add_top_right_review_flag(image: np.ndarray) -> None:
    text = "review needed"
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.52
    thickness = 1
    margin = 18
    (text_w, text_h), baseline = cv2.getTextSize(text, font, scale, thickness)
    x = max(0, image.shape[1] - text_w - margin)
    y = margin + text_h + baseline
    draw_text_shadow(image, text, (x, y), scale=scale, thickness=thickness)


def build_heatmap(image_shape: tuple[int, int, int], predictions: list[dict]) -> np.ndarray:
    heat = np.zeros(image_shape[:2], dtype=np.float32)
    for pred in predictions:
        conf = float(pred.get("confidence", 0.0))
        x1, y1, x2, y2 = box_from_prediction(pred, image_shape)
        if conf <= 0 or x2 <= x1 or y2 <= y1:
            continue
        roi_h = y2 - y1 + 1
        roi_w = x2 - x1 + 1
        gaussian_x = cv2.getGaussianKernel(roi_w, max(roi_w / 6, 1))
        gaussian_y = cv2.getGaussianKernel(roi_h, max(roi_h / 6, 1))
        blob = (gaussian_y @ gaussian_x.T).astype(np.float32)
        blob *= conf / max(float(blob.max()), 1e-6)
        heat[y1 : y2 + 1, x1 : x2 + 1] += blob
    if heat.max() > 0:
        heat /= heat.max()
    return heat


def overlay_heatmap(image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.35) -> np.ndarray:
    heat_uint8 = np.uint8(np.clip(heatmap, 0, 1) * 255)
    colored = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)
    return cv2.addWeighted(colored, alpha, image, 1 - alpha, 0)


# =============================================================================
# Model Inference and Annotation
# =============================================================================
def run_local_inference(model: YOLO, image_path: str, config: PipelineConfig) -> list[dict]:
    results = model.predict(image_path, conf=config.conf, iou=config.iou, imgsz=config.imgsz, device=config.device, verbose=False)
    result = results[0]
    predictions = []
    if result.boxes is None:
        return predictions
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].detach().cpu().numpy().tolist()
        conf = float(box.conf[0].detach().cpu().item())
        cls_id = int(box.cls[0].detach().cpu().item()) if box.cls is not None else 0
        predictions.append(
            {
                "x": (x1 + x2) / 2,
                "y": (y1 + y2) / 2,
                "width": x2 - x1,
                "height": y2 - y1,
                "confidence": conf,
                "class": cls_id,
            }
        )
    return predictions


def aggregate_image_risk(predictions: list[dict], config: PipelineConfig) -> str:
    max_conf = max((confidence_to_percent(pred) for pred in predictions), default=0.0)
    return classify_risk(max_conf, config.risk)


def annotate_image(image: np.ndarray, predictions: list[dict], config: PipelineConfig) -> tuple[np.ndarray, np.ndarray]:
    annotated = image.copy()
    drawable = []
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk_level = classify_risk(conf_pct, config.risk)
        if risk_level != "NONE":
            drawable.append((pred, conf_pct, risk_level))

    for pred, conf_pct, risk_level in drawable:
        x1, y1, x2, y2 = box_from_prediction(pred, annotated.shape)
        style = RISK_STYLES[risk_level]
        cv2.rectangle(annotated, (x1, y1), (x2, y2), style["color"], 2)
        draw_text_shadow(annotated, f"{style['label']} | {conf_pct:.2f}%", (x1, max(20, y1 - 6)), scale=0.46)

    if predictions:
        add_top_right_review_flag(annotated)

    image_risk = aggregate_image_risk(predictions, config)
    max_conf = max((confidence_to_percent(pred) for pred in predictions), default=0.0)
    place_text_top_left(annotated, f"Overall: {RISK_STYLES[image_risk]['label']}", 0)
    place_text_top_left(annotated, f"Model confidence: {max_conf:.2f}%", 1)
    place_text_top_left(annotated, "Decision support only", 2)

    heatmap = build_heatmap(image.shape, predictions)
    heatmap_overlay = overlay_heatmap(annotated, heatmap)
    place_text_top_left(heatmap_overlay, "Heatmap", 3)
    return annotated, heatmap_overlay


def prediction_rows(filename: str, predictions: list[dict], config: PipelineConfig) -> list[dict]:
    if not predictions:
        return [
            {
                "Filename": filename,
                "Diagnosis": "No model finding - review still required",
                "Overall Risk": "NONE",
                "Confidence (%)": 0.0,
                "Risk Label": RISK_STYLES["NONE"]["label"],
                "Finding Count": 0,
                "Location_X": None,
                "Location_Y": None,
            }
        ]

    rows = []
    overall_risk = aggregate_image_risk(predictions, config)
    for pred in predictions:
        conf_pct = confidence_to_percent(pred)
        risk = classify_risk(conf_pct, config.risk)
        rows.append(
            {
                "Filename": filename,
                "Diagnosis": "REVIEW FINDING",
                "Overall Risk": overall_risk,
                "Confidence (%)": conf_pct,
                "Risk Label": RISK_STYLES[risk]["label"],
                "Finding Count": len(predictions),
                "Location_X": round(float(pred.get("x", 0.0)), 2),
                "Location_Y": round(float(pred.get("y", 0.0)), 2),
            }
        )
    return rows


def image_level_summary(filename: str, predictions: list[dict], config: PipelineConfig) -> dict:
    conf_values = [confidence_to_percent(pred) for pred in predictions]
    overall_risk = aggregate_image_risk(predictions, config)
    return {
        "Filename": filename,
        "Prediction Present": bool(predictions),
        "Overall Risk": overall_risk,
        "Overall Risk Label": RISK_STYLES[overall_risk]["label"],
        "Max Confidence (%)": round(max(conf_values, default=0.0), 2),
        "Mean Confidence (%)": round(float(np.mean(conf_values)), 2) if conf_values else 0.0,
        "Finding Count": len(predictions),
        "Review Needed": True,
    }


# =============================================================================
# Optional Ground Truth Metrics
# =============================================================================
def load_ground_truth(path: Optional[str]) -> Optional[pd.DataFrame]:
    if not path or not os.path.exists(path):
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
    recall = tp / (tp + fn) if tp + fn else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return {
        "evaluated_images": int(len(merged)),
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "recall": round(recall, 4),
        "false_negative_rate": round(1 - recall, 4),
        "precision": round(precision, 4),
        "specificity": round(specificity, 4),
    }


# =============================================================================
# Pipeline and CLI
# =============================================================================
def run_pipeline(config: PipelineConfig) -> None:
    os.makedirs(config.output_folder, exist_ok=True)
    os.makedirs(config.heatmap_folder, exist_ok=True)
    log, log_file = make_logger(config.output_folder)
    log("Starting Wrist Assistant")
    log(f"Python: {sys.executable}")
    log(f"NumPy: {np.__version__} ({np.__file__})")
    log(f"OpenCV: {cv2.__version__}")
    log(f"Log file: {log_file}")
    model = YOLO(config.model_path)
    detail_rows = []
    image_rows = []
    files = image_files(config.input_folder)

    if not files:
        log(f"No images found. Put wrist X-rays in: {config.input_folder}")
        return

    log(f"Model: {config.model_path}")
    log(f"Input: {config.input_folder}")
    log(f"Output: {config.output_folder}")
    log(f"Confidence threshold: {config.conf}")
    log("Note: this is decision support only; no finding does not rule out fracture.")

    for filename in files:
        image_path = os.path.join(config.input_folder, filename)
        image = cv2.imread(image_path)
        if image is None:
            log(f"SKIP unreadable image: {filename}")
            continue
        predictions = run_local_inference(model, image_path, config)
        annotated, heatmap_overlay = annotate_image(image, predictions, config)
        cv2.imwrite(os.path.join(config.output_folder, filename), annotated)
        cv2.imwrite(os.path.join(config.heatmap_folder, filename), heatmap_overlay)
        detail_rows.extend(prediction_rows(filename, predictions, config))
        image_rows.append(image_level_summary(filename, predictions, config))
        log(f"{filename}: findings={len(predictions)}, max_conf={image_rows[-1]['Max Confidence (%)']}%")

    detail_df = pd.DataFrame(detail_rows)
    image_df = pd.DataFrame(image_rows)
    ground_truth_df = load_ground_truth(config.ground_truth_file)
    metrics = compute_metrics(image_df, ground_truth_df)

    with pd.ExcelWriter(config.output_file, engine="openpyxl") as writer:
        detail_df.to_excel(writer, sheet_name="Detection Details", index=False)
        image_df.to_excel(writer, sheet_name="Image Summary", index=False)
        pd.DataFrame([{"setting": key, "value": value} for key, value in asdict(config).items() if key != "risk"]).to_excel(
            writer, sheet_name="Config", index=False
        )
        if metrics:
            pd.DataFrame([metrics]).to_excel(writer, sheet_name="Metrics", index=False)

    if metrics:
        with open(config.metrics_file, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, indent=2)

    log(f"Saved report: {config.output_file}")
    log(f"Annotated images: {config.output_folder}")
    log(f"Heatmaps: {config.heatmap_folder}")
    log("Finished Wrist Assistant")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local wrist fracture decision-support inference.")
    parser.add_argument("--input", default=str(WRIST_ROOT / "inputs/wrist_images"), help="Folder containing wrist X-ray images.")
    parser.add_argument("--output", default=str(WRIST_ROOT / "outputs/wrist_results"), help="Folder for annotated images.")
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/runs/detect/wrist_yolo11s_recall_img768/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.01, help="Lower values reduce missed findings but increase false positives.")
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--imgsz", type=int, default=768)
    parser.add_argument("--device", default="0", help="Use 0 for NVIDIA GPU, cpu for CPU.")
    parser.add_argument("--ground-truth", default=None, help="Optional CSV/XLSX with columns: Filename, Has Fracture GT")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = PipelineConfig(
        model_path=args.model,
        input_folder=args.input,
        output_folder=args.output,
        heatmap_folder=str(Path(args.output) / "heatmaps"),
        output_file=str(Path(args.output) / "Wrist_Fracture_Local_Report.xlsx"),
        metrics_file=str(Path(args.output) / "Wrist_Fracture_Local_Metrics.json"),
        ground_truth_file=args.ground_truth,
        conf=args.conf,
        iou=args.iou,
        imgsz=args.imgsz,
        device=args.device,
    )
    run_pipeline(config)


if __name__ == "__main__":
    main()
