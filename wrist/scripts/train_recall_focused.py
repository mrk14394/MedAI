from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolo11s.pt")
    model.train(
        data="wrist_dataset/data.yaml",
        epochs=80,
        imgsz=768,
        batch=8,
        workers=0,
        device=0,
        project="runs/detect",
        name="wrist_yolo11s_recall_img768",
        exist_ok=True,
        patience=30,
        cache=True,
        erasing=0.0,
        cos_lr=True,
        close_mosaic=20,
        plots=True,
    )


if __name__ == "__main__":
    main()
