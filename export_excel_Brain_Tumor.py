import os
import pandas as pd
from inference_sdk import InferenceHTTPClient

# 1. เชื่อมต่อ (เหมือนเดิม)
client = InferenceHTTPClient(
    api_url="https://detect.roboflow.com",
    api_key="DAxVZJ5aCHngmVKdueLo"
)

input_folder = "./images" 
model_id = "brain-tumor-detection-o0ggc-gorvo/1"

# สร้างลิสต์ไว้เก็บข้อมูลสรุป
summary_data = []

print("เริ่มการวินิจฉัยและบันทึกข้อมูลลง Excel...")

# 2. วนลูปประมวลผล
for filename in os.listdir(input_folder):
    if filename.endswith((".jpg", ".png", ".jpeg")):
        image_path = os.path.join(input_folder, filename)
        
        # เรียก AI วินิจฉัย
        result = client.infer(inference_input=image_path, model_id=model_id)
        
        predictions = result.get('predictions', [])
        
        if not predictions:
            # กรณีไม่พบเนื้องอก
            summary_data.append({
                "Filename": filename,
                "Status": "Normal",
                "Confidence (%)": 0,
                "Number of Tumors": 0
            })
            print(f"⚪ {filename}: Normal")
        else:
            # กรณีพบเนื้องอก (อาจจะพบมากกว่า 1 จุดใน 1 รูป)
            for pred in predictions:
                conf = pred['confidence'] * 100
                summary_data.append({
                    "Filename": filename,
                    "Status": "Tumor Detected",
                    "Confidence (%)": round(conf, 2),
                    "Number of Tumors": len(predictions),
                    "Box_Center_X": pred['x'],
                    "Box_Center_Y": pred['y']
                })
            print(f"🔴 {filename}: Found {len(predictions)} tumor(s)")

# 3. แปลงเป็น Excel ด้วย Pandas
df = pd.DataFrame(summary_data)
output_file = "MedAI_Diagnosis_Report.xlsx"
df.to_excel(output_file, index=False)

print(f"\n✅ เสร็จสิ้น! ไฟล์สรุปผลถูกบันทึกไว้ที่: {output_file}")