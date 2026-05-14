import cv2
import numpy as np
from ultralytics import YOLO

# === 1. CONFIG & MEDICAL SETTINGS ===
model = YOLO("yolov8n.pt") # ในอนาคตเปลี่ยนเป็นโมเดลที่เทรนหา 'wrist' หรือ 'vein'
PREDICTION_WINDOW = 30     # พยากรณ์แนวโน้มล่วงหน้า 30 เฟรม
LIPID_THRESHOLD = 200      # ค่าขีดจำกัดสมมติ

# สีสำหรับ Medical HUD
MED_SAFE = (0, 255, 100)   # เขียว
MED_WARN = (0, 165, 255)   # ส้ม
MED_CRITICAL = (0, 0, 255) # แดง

# === 2. ADAPTIVE KALMAN FILTER (ปรับจาก FCS v.4) ===
# เพิ่มมิติเพื่อกรองค่า "สัญญาณสุขภาพ" (Signal) นอกเหนือจาก "พิกัด" (Position)
kf = cv2.KalmanFilter(6, 3) 
# x, y (พิกัด), s (ค่าสัญญาณ), vx, vy, vs (ความเร็วการเปลี่ยนแปลง)
kf.transitionMatrix = np.array([
    [1,0,0,1,0,0], 
    [0,1,0,0,1,0], 
    [0,0,1,0,0,1], # แถวที่ 3 คือการเปลี่ยนแปลงของค่า Cholesterol
    [0,0,0,1,0,0], 
    [0,0,0,0,1,0], 
    [0,0,0,0,0,1]
], np.float32)

kf.measurementMatrix = np.eye(3, 6, dtype=np.float32)
kf.processNoiseCov = np.eye(6, dtype=np.float32) * 0.03

# === 3. CORE MEDICAL LOGIC ===
def process_med_cortana(frame, raw_signal_value):
    results = model(frame, stream=True)
    
    for r in results:
        boxes = r.boxes.xyxy.cpu().numpy()
        for box in boxes:
            # สมมติว่าเจอเป้าหมาย (เช่น ข้อมือ หรือ แขน)
            cx, cy = int((box[0]+box[2])/2), int((box[1]+box[3])/2)
            
            # --- ADAPTIVE TRACKING & PREDICTION ---
            # ส่งค่า (พิกัด x, y และ ค่าสัญญาณดิบ) เข้า Kalman
            measured = np.array([[np.float32(cx)], [np.float32(cy)], [np.float32(raw_signal_value)]], np.float32)
            kf.correct(measured)
            predicted = kf.predict()
            
            # ดึงค่าที่ถูก "ขัดเกลา" แล้ว (Smoothed Signal)
            smooth_val = predicted[2,0]
            trend = predicted[5,0] # ความเร็วการเปลี่ยนแปลง (Trend)
            
            # --- MEDICAL DECISION (Adaptive) ---
            status_color = MED_SAFE
            msg = "STABLE"
            
            if smooth_val > LIPID_THRESHOLD:
                status_color = MED_CRITICAL
                msg = "HIGH ALERT"
            elif trend > 0.5: # ถ้าค่าพุ่งขึ้นเร็วเกินไป
                status_color = MED_WARN
                msg = "TREND RISING"

            # HUD DRAWING
            cv2.rectangle(frame, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), status_color, 2)
            cv2.putText(frame, f"ANALYZING: {msg}", (int(box[0]), int(box[1]-10)), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 2)
            
            # แสดงค่า Cholesterol แบบ Real-time
            cv2.putText(frame, f"VALUE: {smooth_val:.1f} mg/dL", (50, 50), 
                        cv2.FONT_HERSHEY_DUPLEX, 1, status_color, 2)
            cv2.putText(frame, f"TREND: {'+' if trend > 0 else ''}{trend:.2f}", (50, 90), 
                        cv2.FONT_HERSHEY_DUPLEX, 0.7, status_color, 1)

    return frame

# ในการใช้งานจริง: loop รับภาพจากกล้อง + รับค่าจาก Sensor Ultrasonic