import os
import pandas as pd
import cv2
import base64
import numpy as np
from inference_sdk import InferenceHTTPClient

# 1. เชื่อมต่อระบบ
client = InferenceHTTPClient(
    api_url="https://detect.roboflow.com",
    api_key="DAxVZJ5aCHngmVKdueLo"
)

# --- ตั้งค่าตามระบบ ---
input_folder = "./wrist_images" 
output_folder = "./wrist_results"
workflow_id = "detect-count-and-visualize" 
workspace_name = "pasudes-workspace"
output_file = "Wrist_Fracture_Diagnosis_Report.xlsx"

summary_data = []
if not os.path.exists(output_folder): os.makedirs(output_folder)

print(f"กำลังรัน Model: wrist-junk-vz5gn/1 ผ่าน Workflow...")

# 2. วนลูปประมวลผล
for filename in os.listdir(input_folder):
    if filename.endswith((".jpg", ".png", ".jpeg")):
        image_path = os.path.join(input_folder, filename)
        
        result = client.run_workflow(
            workspace_name=workspace_name, 
            workflow_id=workflow_id, 
            images={"image": image_path}
        )

        output = result[0] if isinstance(result, list) else result
        
        # ดึงข้อมูลจากโหนด 'predictions' 
        predictions_data = output.get('predictions', [])
        # เจาะชั้นใน (กรณีมาเป็น dict)
        if isinstance(predictions_data, dict):
            predictions = predictions_data.get('predictions', [])
        else:
            predictions = predictions_data

        # กรองเฉพาะจุดหักจริงๆ
        valid_predictions = [p for p in predictions if isinstance(p, dict) and 'x' in p]

        if not valid_predictions:
            summary_data.append({
                "Filename": filename,
                "Diagnosis": "No Fracture Detected",
                "Confidence (%)": 0,
                "Fracture Count": 0
            })
            print(f"✅ {filename}: ปกติ")
        else:
            # --- ดึงรูปที่ AI วงมาให้แล้วจาก Workflow ---
            annotated_node = output.get('output_image')
            img_b64 = None
            
            if isinstance(annotated_node, dict):
                img_b64 = annotated_node.get('value')
            elif isinstance(annotated_node, str):
                img_b64 = annotated_node

            if img_b64:
                try:
                    # แก้ไข header ของ base64 ถ้ามี
                    if "," in img_b64: img_b64 = img_b64.split(",")[1]
                    img_data = base64.b64decode(img_b64)
                    nparr = np.frombuffer(img_data, np.uint8)
                    img_result = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    cv2.imwrite(os.path.join(output_folder, filename), img_result)
                except:
                    pass
            
            # เก็บข้อมูลลง Excel
            for pred in valid_predictions:
                conf = pred.get('confidence', 0) * 100
                summary_data.append({
                    "Filename": filename,
                    "Diagnosis": "FRACTURE DETECTED",
                    "Confidence (%)": round(conf, 2),
                    "Fracture Count": len(valid_predictions),
                    "Location_X": pred.get('x'),
                    "Location_Y": pred.get('y')
                })
            print(f"⚠️ {filename}: ตรวจพบ {len(valid_predictions)} ตำแหน่ง")

# 3. บันทึก Excel
if summary_data:
    df = pd.DataFrame(summary_data)
    df.to_excel(output_file, index=False)
    print(f"\nประมวลผลเสร็จสิ้น รายงานอยู่ที่: {output_file}")
    print(f"📸 รูปวงไว้ให้ อยู่ใน: {output_folder}")