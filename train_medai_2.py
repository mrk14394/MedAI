from ultralytics import YOLO
import os

def start_training_xray():
    # 1. แก้ Path ให้ชี้ไปที่โฟลเดอร์ X-ray
    base_path = r"C:\Users\USER\Desktop\MedAI"
    target_folder = "X-ray-and-Mri-Detection-1" # แก้ชื่อให้ตรงตามโฟลเดอร์จริง
    yaml_path = os.path.join(base_path, target_folder, "data.yaml")

    if not os.path.exists(yaml_path):
        print(f"ระบบหาไม่เจอที่: {yaml_path}")
        return

    print(f"SYSTEM: พบเป้าหมายที่ {yaml_path}")
    print("Training X-ray & MRI...")

    # 2. โหลดโมเดลตั้งต้น
    model = YOLO("yolov8n.pt")

    # 3. เริ่มการเทรน
    model.train(
        data=yaml_path,
        epochs=20,         # X-ray อาจจะซับซ้อนกว่าข้อมือ เลยเพิ่มรอบนิดนึง
        imgsz=640,
        batch=8,
        name="MedAI_Xray_Model" # ตั้งชื่อแยกไว้ จะได้ไม่ทับกับของ Wrist
    )

if __name__ == "__main__":
    start_training_xray()