from ultralytics import YOLO


def main() -> None:
    model = YOLO(r"runs/detect/runs/detect/wrist_yolo11n_local/weights/best.pt")
    thresholds = [0.25, 0.15, 0.10, 0.05, 0.02, 0.01]

    for conf in thresholds:
        metrics = model.val(
            data="wrist_dataset/data.yaml",
            split="test",
            imgsz=640,
            batch=8,
            workers=0,
            device="cpu",
            conf=conf,
            iou=0.7,
            plots=False,
            verbose=False,
            project="runs/detect",
            name=f"wrist_test_conf_{str(conf).replace('.', 'p')}",
            exist_ok=True,
        )
        box = metrics.box
        print(
            f"conf={conf:.2f} "
            f"precision={float(box.p[0]):.4f} "
            f"recall={float(box.r[0]):.4f} "
            f"map50={float(box.map50):.4f} "
            f"map50_95={float(box.map):.4f}"
        )


if __name__ == "__main__":
    main()
