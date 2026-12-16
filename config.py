import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "buildsure-ai-complete-m1-m4-secret")
    DATABASE_PATH = os.path.join(BASE_DIR, "database", "buildsure_complete.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ANNOTATED_FOLDER = os.path.join(BASE_DIR, "static", "annotated")
    SAMPLE_IMAGES_FOLDER = os.path.join(BASE_DIR, "sample_images")
    REPORTS_FOLDER = os.path.join(BASE_DIR, "reports")
    MODELS_FOLDER = os.path.join(BASE_DIR, "models")
    YOLO_PERSON_WEIGHTS = os.path.join(MODELS_FOLDER, "yolov8n.pt")
    YOLO_PPE_WEIGHTS = os.path.join(MODELS_FOLDER, "ppe_yolov8.pt")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}
