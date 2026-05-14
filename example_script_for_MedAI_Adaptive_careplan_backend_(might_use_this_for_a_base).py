import pandas as pd

# สมมติฐานข้อมูลคนไข้ (ในอนาคตดึงจาก SQL)
patients = {
    "P001": {"name": "Suphavit", "chronic_disease": "Kidney Disease", "meds": ["Drug_A", "Drug_B"]},
    "P002": {"name": "Alcina", "chronic_disease": "None", "meds": ["Drug_A"]}
}

def calculate_risk_score(wrist_results, brain_results):
    """
    Logic : รวมผลจาก AI หลายตัวมาเป็นคะแนนเดียว
    """
    risk_score = 0
    alerts = []

    # 1. เช็กผลจาก AI ข้อมือหัก
    if wrist_results['fracture_detected']:
        risk_score += 40
        alerts.append("Detected: Wrist Fracture")
        if wrist_results['confidence'] > 90:
            risk_score += 10 #มั่นใจมาก ต้องรีบเช็ค

    # 2. เช็กผลจาก AI เนื้องอกในสมอง
    if brain_results['tumor_detected']:
        risk_score += 50
        alerts.append("Urgent: Brain Tumor Detected")

    return risk_score, alerts

# --- จำลองสถานการณ์ (Scenario) ---
# ข้อมูลที่ได้จากสคริปต์ AI ที่เขียนกันก่อนหน้านี้ ดะก็แก้ทีหลัง รอได้ใช้กับข้อมูลจริง
wrist_output = {"fracture_detected": True, "confidence": 95}
brain_output = {"tumor_detected": False, "confidence": 0}

score, status_alerts = calculate_risk_score(wrist_output, brain_output)

# --- สิ่งที่ Staff จะเห็นบน Dashboard ---
print(f"--- [ STAFF DASHBOARD ] ---")
print(f"Patient ID: P001 | Name: {patients['P001']['name']}")
print(f"Risk Level: {'CRITICAL' if score > 70 else 'MONITORING' if score > 30 else 'STABLE'}")
print(f"Health Alerts: {', '.join(status_alerts)}")
print(f"Adaptive Action: {'Notify Doctor Immediately' if score > 50 else 'Send Rehab Video Phase 1'}")