from ultralytics import YOLO
import os

def start_training():
    # หาที่อยู่ปัจจุบันของไฟล์นี้ 
    base_path = os.path.dirname(os.path.abspath(__file__))
    
    # ระบุชื่อโฟลเดอร์ Dataset 
    # โฟลเดอร์คือ 'wrist-junk-vz5gn' 
    target_folder = "Wrist-junk-1" 
    
    yaml_path = os.path.join(base_path, target_folder, "data.yaml")

    if not os.path.exists(yaml_path):
        print(f"❌ หาไฟล์ไม่เจอที่: {yaml_path}")
        print("--- รายชื่อไฟล์ในโฟลเดอร์ปัจจุบัน ---")
        print(os.listdir(base_path))
        return

    # เริ่มการ Train
    model = YOLO("yolov8n.pt")
    
    print("ระบบกำลังเริ่มเรียนรู้ข้อมูลจาก Wrist-Junk...")
    model.train(
        data=yaml_path,
        epochs=15,
        imgsz=640,
        batch=16,
        name="MedAI_Wrist_Model"
    )

if __name__ == "__main__":
    start_training()