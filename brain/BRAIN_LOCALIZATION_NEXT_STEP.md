# Brain Localization Next Step

Current priority is localization first.

Dataset:
- D:\MedAI_Workspace\MedAI\datasets\brain_detection_yolov11
- Classes: glioma, meningioma, pituitary
- Split sizes: train 2144, valid 612, test 308

Recommended first run:
- Use `run_train_brain_detector.ps1`
- Start with `yolo11n.pt`
- Goal: learn to place boxes in the correct intracranial region before adding classification support.

After localization becomes stable:
1. Tune confidence / NMS / review-needed rules
2. Validate false negatives carefully
3. Add classification as a second stage, not first
