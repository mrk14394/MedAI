import csv
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


ROOT = Path("wrist_dataset")
MODEL_PATH = Path("runs/detect/runs/detect/wrist_yolo11s_recall_img768/weights/best.pt")
OUT_DIR = Path("runs/detect/wrist_yolo11s_recall_img768_clinical_review")
THRESHOLDS = [0.50, 0.40, 0.30, 0.25, 0.20, 0.15, 0.10, 0.07, 0.05, 0.03, 0.02, 0.01, 0.005]
IOU_THRESHOLD = 0.50


def yolo_to_xyxy(row: list[float], image_w: int, image_h: int) -> tuple[float, float, float, float]:
    _, cx, cy, w, h = row
    x1 = (cx - w / 2) * image_w
    y1 = (cy - h / 2) * image_h
    x2 = (cx + w / 2) * image_w
    y2 = (cy + h / 2) * image_h
    return x1, y1, x2, y2


def iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union else 0.0


def label_path_for(image_path: Path) -> Path:
    return ROOT / "test" / "labels" / f"{image_path.stem}.txt"


def load_gt(image_path: Path, image_w: int, image_h: int) -> list[tuple[float, float, float, float]]:
    label_path = label_path_for(image_path)
    if not label_path.exists() or label_path.stat().st_size == 0:
        return []
    boxes = []
    for line in label_path.read_text(encoding="utf-8").splitlines():
        values = [float(part) for part in line.split()]
        boxes.append(yolo_to_xyxy(values, image_w, image_h))
    return boxes


def match_counts(gt_boxes, pred_boxes, threshold: float) -> tuple[int, int, int]:
    preds = [box for box in pred_boxes if box[4] >= threshold]
    preds.sort(key=lambda item: item[4], reverse=True)
    used_gt: set[int] = set()
    tp = 0
    fp = 0

    for pred in preds:
        pred_box = pred[:4]
        best_iou = 0.0
        best_idx = None
        for idx, gt_box in enumerate(gt_boxes):
            if idx in used_gt:
                continue
            score = iou(pred_box, gt_box)
            if score > best_iou:
                best_iou = score
                best_idx = idx
        if best_idx is not None and best_iou >= IOU_THRESHOLD:
            used_gt.add(best_idx)
            tp += 1
        else:
            fp += 1

    fn = len(gt_boxes) - tp
    return tp, fp, fn


def draw_review_image(image, gt_boxes, pred_boxes, threshold: float, dest: Path) -> None:
    canvas = image.copy()
    for x1, y1, x2, y2 in gt_boxes:
        cv2.rectangle(canvas, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
        cv2.putText(canvas, "GT", (int(x1), max(15, int(y1) - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
    for x1, y1, x2, y2, conf in pred_boxes:
        if conf < threshold:
            continue
        cv2.rectangle(canvas, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
        cv2.putText(canvas, f"P {conf:.2f}", (int(x1), int(y2) + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    cv2.imwrite(str(dest), canvas)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(MODEL_PATH))
    image_paths = sorted((ROOT / "test" / "images").glob("*.*"))
    rows = []
    cached = []

    for image_path in image_paths:
        image = cv2.imread(str(image_path))
        h, w = image.shape[:2]
        gt_boxes = load_gt(image_path, w, h)
        result = model.predict(str(image_path), conf=0.001, iou=0.7, imgsz=768, device=0, verbose=False)[0]
        pred_boxes = []
        if result.boxes is not None:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].detach().cpu().numpy().tolist()
                conf = float(box.conf[0].detach().cpu().item())
                pred_boxes.append((x1, y1, x2, y2, conf))
        cached.append((image_path, image, gt_boxes, pred_boxes))

    best = None
    for threshold in THRESHOLDS:
        tp = fp = fn = images_with_fn = images_with_fp = 0
        for _, _, gt_boxes, pred_boxes in cached:
            c_tp, c_fp, c_fn = match_counts(gt_boxes, pred_boxes, threshold)
            tp += c_tp
            fp += c_fp
            fn += c_fn
            images_with_fn += int(c_fn > 0)
            images_with_fp += int(c_fp > 0)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        rows.append(
            {
                "threshold": threshold,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "false_negative_rate": round(1 - recall, 4),
                "images_with_fn": images_with_fn,
                "images_with_fp": images_with_fp,
            }
        )
        if best is None or recall > best["recall"] or (recall == best["recall"] and precision > best["precision"]):
            best = rows[-1]

    with (OUT_DIR / "operating_points.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    review_dir = OUT_DIR / f"false_negative_review_conf_{str(best['threshold']).replace('.', 'p')}"
    review_dir.mkdir(parents=True, exist_ok=True)
    saved = 0
    for image_path, image, gt_boxes, pred_boxes in cached:
        _, _, fn = match_counts(gt_boxes, pred_boxes, best["threshold"])
        if fn > 0 and saved < 80:
            draw_review_image(image, gt_boxes, pred_boxes, best["threshold"], review_dir / image_path.name)
            saved += 1

    print("Best operating point:", best)
    print(f"Saved threshold table: {OUT_DIR / 'operating_points.csv'}")
    print(f"Saved false-negative review images: {review_dir}")


if __name__ == "__main__":
    main()
