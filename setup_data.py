from roboflow import Roboflow

# ใส่ Private API Key ของคุณที่นี่
rf = Roboflow(api_key="DAxVZJ5aCHngmVKdueLo")

# Wrist-Junk (vz5gn)
dataset_wrist = rf.project("wrist-junk-vz5gn").version(1).download("yolov8")

# X-ray-and-Mri-Detection (9f5dv)
dataset_med = rf.project("x-ray-and-mri-detection-9f5dv").version(1).download("yolov8")

print("--- เม้งแตก ---")