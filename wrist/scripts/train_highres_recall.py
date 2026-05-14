from ultralytics import YOLO


def main() -> None:
    model = YOLO("yolo11s.pt")
    model.train(
        data="wrist_dataset/data.yaml",
        epochs=60,
        imgsz=960,
        batch=4,
        workers=0,
        device=0,
        project="runs/detect",
        name="wrist_yolo11s_recall_img960",
        exist_ok=True,
        patience=25,
        cache=False,
        erasing=0.0,
        cos_lr=True,
        close_mosaic=15,
        plots=True,
    )


if __name__ == "__main__":
    main()
