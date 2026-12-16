import os
import shutil
from config import Config


def download_yolov8_weights():
    os.makedirs(Config.MODELS_FOLDER, exist_ok=True)
    target_path = Config.YOLO_PERSON_WEIGHTS
    if os.path.exists(target_path):
        print(f"[OK] YOLOv8n weights already present at: {target_path}")
        return

    try:
        from ultralytics import YOLO

        print("[INFO] Downloading pretrained YOLOv8n weights via Ultralytics...")
        model = YOLO("yolov8n.pt")
        if os.path.exists("yolov8n.pt"):
            shutil.move("yolov8n.pt", target_path)
        print(f"[OK] Saved YOLOv8n weights to: {target_path}")
    except Exception as exc:
        print(f"[WARN] Could not download YOLOv8 weights automatically ({exc}).")
        print("[INFO] BuildSure AI will automatically use its OpenCV CV + HSV/Structural fallback engine.")


if __name__ == "__main__":
    download_yolov8_weights()
