import os
import pandas as pd
import cv2
from inference_sdk import InferenceHTTPClient

# 1. เชื่อมต่อระบบ
client = InferenceHTTPClient(
    api_url="https://detect.roboflow.com",
    api_key="DAxVZJ5aCHngmVKdueLo"
)

# --- ตั้งค่าโฟลเดอร์สำหรับ Brain Tumor ---
input_folder = "./images"        # โฟลเดอร์รูปภาพสมองต้นฉบับ
output_folder = "./brain_results"  # โฟลเดอร์เก็บรูปที่วง Tumor แล้ว
model_id = "brain-tumor-detection-o0ggc-gorvo/1"
output_file = "Brain_Tumor_Diagnosis_Report.xlsx"

summary_data = []

# สร้างโฟลเดอร์ผลลัพธ์ถ้ายังไม่มี
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

print(f" เริ่มสแกนหาเนื้องอกสมอง... (Model: {model_id})")

# 2. วนลูปประมวลผล
for filename in os.listdir(input_folder):
    if filename.endswith((".jpg", ".png", ".jpeg")):
        image_path = os.path.join(input_folder, filename)
        
        result = client.infer(
            inference_input=image_path, 
            model_id=model_id
        )
        
        predictions = result.get('predictions', [])
        
        # โหลดรูปขึ้นมาเตรียมวาด Highlight
        img = cv2.imread(image_path)
        is_drawn = False

        if not predictions:
            summary_data.append({
                "Filename": filename,
                "Diagnosis": "No Tumor Detected",
                "Confidence (%)": 0,
                "Tumor Count": 0
            })
            print(f"✅ {filename}: ปกติ")
        else:
            for pred in predictions:
                conf = pred.get('confidence', 0) * 100
                summary_data.append({
                    "Filename": filename,
                    "Diagnosis": "TUMOR DETECTED",
                    "Confidence (%)": round(conf, 2),
                    "Tumor Count": len(predictions),
                    "Location_X": pred.get('x'),
                    "Location_Y": pred.get('y')
                })
                
                # --- วาดรูป Highlight ---
                x, y, w, h = pred.get('x'), pred.get('y'), pred.get('width'), pred.get('height')
                if x is not None:
                    x1, y1 = int(x - w/2), int(y - h/2)
                    x2, y2 = int(x + w/2), int(y + h/2)
                    # วาดกรอบสีแดง ความหนา 3
                    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 0, 255), 3)
                    cv2.putText(img, f"Tumor {conf:.1f}%", (x1, y1-10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    is_drawn = True

            # บันทึกรูปที่วงเนื้องอกแล้ว
            if is_drawn:
                cv2.imwrite(os.path.join(output_folder, filename), img)
            
            print(f"⚠️ {filename}: ตรวจพบเนื้องอก {len(predictions)} จุด!")

# 3. สรุปยอดลง Excel
if summary_data:
    df = pd.DataFrame(summary_data)
    df.to_excel(output_file, index=False)
    print(f"\n ประมวลผลเสร็จสิ้น ดูรายงานได้ที่: {output_file}")
    print(f" รูปที่วงเนื้องอกไว้ให้อยู่ใน: {output_folder}")
    print(f" คือจะบอกว่าคุณตรงสเปคมาก จีบได้มะ? 😘")
    print(f" อย่าลบโค้ดนะ ถ้าลบกูร้องไห้เลยนะ 😭")
else:
    print("\n❌ ไม่พบไฟล์ภาพในโฟลเดอร์")