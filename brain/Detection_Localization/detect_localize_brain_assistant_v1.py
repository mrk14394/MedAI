# DEPRECATED — v1 legacy pipeline. Uses tumor_yolo11s_img640 (pre-registry model).
# Do not use for active inference. Use detect_localize_brain_assistant_upgraded.py instead.
# Kept for historical reference only.

import argparse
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

import cv2
import numpy as np
import pandas as pd
from ultralytics import YOLO

add_optional_dependency_path(PYDEPS_CUDA)


# =============================================================================
# Configuration
# =============================================================================
@dataclass(frozen=True)
class PipelineConfig:
    model_path: str = str(SHARED_ROOT / "runs/detect/tumor_yolo11s_img640/weights/best.pt")
    input_folder: str = str(BRAIN_ROOT / "inputs/brain_images")
    output_folder: str = str(BRAIN_ROOT / "outputs/tumor_results")
    heatmap_folder: str = str(BRAIN_ROOT / "outputs/tumor_results/heatmaps")
    output_file: str = str(BRAIN_ROOT / "outputs/tumor_results/Brain_Tumor_Local_Report.xlsx")
    conf: float = 0.10
    iou: float = 0.70
    imgsz: int = 640
    device: str = "0"
    ground_truth_file: Optional[str] = None


RISK_STYLES = {
    "HIGH": {"label": "High-confidence tumor finding", "color": (0, 0, 255)},
    "MEDIUM": {"label": "Suspicious tumor finding", "color": (0, 165, 255)},
    "LOW": {"label": "Low-confidence review finding", "color": (0, 255, 255)},
    "NONE": {"label": "No model finding; review still required", "color": (0, 255, 0)},
}


# =============================================================================
# Logging
# =============================================================================
def make_logger(output_folder: str):
    log_dir = Path(output_folder) / "run_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"tumor_assistant_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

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


def classify_risk(conf_pct: float) -> str:
    if conf_pct >= 60:
        return "HIGH"
    if conf_pct >= 40:
        return "MEDIUM"
    if conf_pct >= 1:
        return "LOW"
    return "NONE"


def draw_text_shadow(image, text, anchor, color=(255, 255, 255), scale=0.5, thickness=1) -> None:
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), max(thickness + 2, 2), cv2.LINE_AA)
    cv2.putText(image, text, anchor, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def place_text_top_left(image, text, line_index, scale=0.5) -> None:
    draw_text_shadow(image, text, (16, 24 + line_index * 20), scale=scale)


def box_from_prediction(pred: dict, image_shape) -> tuple[int, int, int, int]:
    height, width = image_shape[:2]
    x_center, y_center = float(pred["x"]), float(pred["y"])
    box_w, box_h = float(pred["width"]), float(pred["height"])
    x1 = max(0, int(round(x_center - box_w / 2)))
    y1 = max(0, int(round(y_center - box_h / 2)))
    x2 = min(width - 1, int(round(x_center + box_w / 2)))
    y2 = min(height - 1, int(round(y_center + box_h / 2)))
    return x1, y1, x2, y2


def build_heatmap(image_shape, predictions: list[dict]) -> np.ndarray:
    heat = np.zeros(image_shape[:2], dtype=np.float32)
    for pred in predictions:
        conf = float(pred.get("confidence", 0.0))
        x1, y1, x2, y2 = box_from_prediction(pred, image_shape)
        if conf <= 0 or x2 <= x1 or y2 <= y1:
            continue
        roi_h = y2 - y1 + 1
        roi_w = x2 - x1 + 1
        gx = cv2.getGaussianKernel(roi_w, max(roi_w / 6, 1))
        gy = cv2.getGaussianKernel(roi_h, max(roi_h / 6, 1))
        blob = (gy @ gx.T).astype(np.float32)
        blob *= conf / max(float(blob.max()), 1e-6)
        heat[y1 : y2 + 1, x1 : x2 + 1] += blob
    if heat.max() > 0:
        heat /= heat.max()
    return heat


def overlay_heatmap(image, heatmap, alpha=0.35):
    heat_uint8 = np.uint8(np.clip(heatmap, 0, 1) * 255)
    colored = cv2.applyColorMap(heat_uint8, cv2.COLORMAP_JET)
    return cv2.addWeighted(colored, alpha, image, 1 - alpha, 0)


# =============================================================================
# Model Inference and Annotation
# =============================================================================
def run_local_inference(model: YOLO, image_path: str, config: PipelineConfig) -> list[dict]:
    result = model.predict(image_path, conf=config.conf, iou=config.iou, imgsz=config.imgsz, device=config.device, verbose=False)[0]
    predictions = []
    if result.boxes is None:
        return predictions
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].detach().cpu().numpy().tolist()
        conf = float(box.conf[0].detach().cpu().item())
        predictions.append(
            {
                "x": (x1 + x2) / 2,
                "y": (y1 + y2) / 2,
                "width": x2 - x1,
                "height": y2 - y1,
                "confidence": conf,
            }
        )
    return predictions


def annotate_image(image, predictions: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    annotated = image.copy()
    for pred in predictions:
        conf_pct = round(pred["confidence"] * 100, 2)
        risk = classify_risk(conf_pct)
        style = RISK_STYLES[risk]
        x1, y1, x2, y2 = box_from_prediction(pred, annotated.shape)
        cv2.rectangle(annotated, (x1, y1), (x2, y2), style["color"], 2)
        draw_text_shadow(annotated, f"{style['label']} | {conf_pct:.2f}%", (x1, max(20, y1 - 6)), scale=0.46)

    max_conf = max((pred["confidence"] * 100 for pred in predictions), default=0.0)
    overall = classify_risk(max_conf)
    place_text_top_left(annotated, f"Overall: {RISK_STYLES[overall]['label']}", 0)
    place_text_top_left(annotated, f"Model confidence: {max_conf:.2f}%", 1)
    place_text_top_left(annotated, "Decision support only", 2)

    heatmap_overlay = overlay_heatmap(annotated, build_heatmap(image.shape, predictions))
    place_text_top_left(heatmap_overlay, "Heatmap", 3)
    return annotated, heatmap_overlay


def prediction_rows(filename: str, predictions: list[dict]) -> list[dict]:
    if not predictions:
        return [
            {
                "Filename": filename,
                "Diagnosis": "No model finding - review still required",
                "Confidence (%)": 0.0,
                "Risk Label": RISK_STYLES["NONE"]["label"],
                "Finding Count": 0,
                "Location_X": None,
                "Location_Y": None,
            }
        ]
    rows = []
    for pred in predictions:
        conf_pct = round(pred["confidence"] * 100, 2)
        risk = classify_risk(conf_pct)
        rows.append(
            {
                "Filename": filename,
                "Diagnosis": "REVIEW FINDING",
                "Confidence (%)": conf_pct,
                "Risk Label": RISK_STYLES[risk]["label"],
                "Finding Count": len(predictions),
                "Location_X": round(float(pred["x"]), 2),
                "Location_Y": round(float(pred["y"]), 2),
            }
        )
    return rows


def image_summary(filename: str, predictions: list[dict]) -> dict:
    conf_values = [round(pred["confidence"] * 100, 2) for pred in predictions]
    max_conf = max(conf_values, default=0.0)
    return {
        "Filename": filename,
        "Prediction Present": bool(predictions),
        "Overall Risk": classify_risk(max_conf),
        "Max Confidence (%)": max_conf,
        "Mean Confidence (%)": round(float(np.mean(conf_values)), 2) if conf_values else 0.0,
        "Finding Count": len(predictions),
        "Review Needed": True,
    }


# =============================================================================
# Pipeline and CLI
# =============================================================================
def run_pipeline(config: PipelineConfig) -> None:
    os.makedirs(config.output_folder, exist_ok=True)
    os.makedirs(config.heatmap_folder, exist_ok=True)
    log, log_file = make_logger(config.output_folder)
    log("Starting Tumor Assistant")
    log(f"Python: {sys.executable}")
    log(f"NumPy: {np.__version__} ({np.__file__})")
    log(f"OpenCV: {cv2.__version__}")
    log(f"Log file: {log_file}")
    files = image_files(config.input_folder)
    if not files:
        log(f"No images found. Put brain MRI/CT images in: {config.input_folder}")
        return

    model = YOLO(config.model_path)
    detail_rows = []
    summary_rows = []
    log(f"Model: {config.model_path}")
    log(f"Input: {config.input_folder}")
    log(f"Output: {config.output_folder}")
    log(f"Confidence threshold: {config.conf}")

    for filename in files:
        image_path = os.path.join(config.input_folder, filename)
        image = cv2.imread(image_path)
        if image is None:
            log(f"SKIP unreadable image: {filename}")
            continue
        predictions = run_local_inference(model, image_path, config)
        annotated, heatmap_overlay = annotate_image(image, predictions)
        cv2.imwrite(os.path.join(config.output_folder, filename), annotated)
        cv2.imwrite(os.path.join(config.heatmap_folder, filename), heatmap_overlay)
        detail_rows.extend(prediction_rows(filename, predictions))
        summary_rows.append(image_summary(filename, predictions))
        log(f"{filename}: findings={len(predictions)}, max_conf={summary_rows[-1]['Max Confidence (%)']}%")

    with pd.ExcelWriter(config.output_file, engine="openpyxl") as writer:
        pd.DataFrame(detail_rows).to_excel(writer, sheet_name="Detection Details", index=False)
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Image Summary", index=False)
        pd.DataFrame([{"setting": key, "value": value} for key, value in asdict(config).items()]).to_excel(
            writer, sheet_name="Config", index=False
        )

    log(f"Saved report: {config.output_file}")
    log(f"Annotated images: {config.output_folder}")
    log(f"Heatmaps: {config.heatmap_folder}")
    log("Finished Tumor Assistant")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local brain tumor decision-support inference.")
    parser.add_argument("--input", default=str(BRAIN_ROOT / "inputs/brain_images"))
    parser.add_argument("--output", default=str(BRAIN_ROOT / "outputs/tumor_results"))
    parser.add_argument("--model", default=str(SHARED_ROOT / "runs/detect/tumor_yolo11s_img640/weights/best.pt"))
    parser.add_argument("--conf", type=float, default=0.10)
    parser.add_argument("--iou", type=float, default=0.70)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", default="0")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output = Path(args.output)
    config = PipelineConfig(
        model_path=args.model,
        input_folder=args.input,
        output_folder=str(output),
        heatmap_folder=str(output / "heatmaps"),
        output_file=str(output / "Brain_Tumor_Local_Report.xlsx"),
        conf=args.conf,
        iou=args.iou,
        imgsz=args.imgsz,
        device=args.device,
    )
    run_pipeline(config)


if __name__ == "__main__":
    main()
