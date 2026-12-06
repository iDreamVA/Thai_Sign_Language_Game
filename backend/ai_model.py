from typing import List, Dict
import numpy as np


class SignLanguageModel:
    """คลาสจัดการโมเดล AI (LSTM + MediaPipe/OpenCV) สำหรับทำนายท่าภาษามือ"""
    def __init__(self, model_path: str):
        self.model_path: str = model_path
        self.model: object = None
        self.labels: List[str] = []
        self.load_model()

    def load_model(self) -> None:
        # TODO: เพื่อนฝั่ง AI ใส่โค้ดโหลดโมเดล LSTM และรายชื่อ labels ตรงนี้
        # เช่น self.model = tf.keras.models.load_model(self.model_path)
        print(f"[AI Model] Loading model from {self.model_path}...")

    def extract_keypoints(self, frame: np.ndarray) -> np.ndarray:
        # TODO: เพื่อนฝั่ง AI ใส่โค้ด MediaPipe / OpenCV สกัดจุดบนมือและร่างกาย
        return np.zeros((30, 1662))

    def predict(self, frame: np.ndarray) -> Dict[str, any]:
        keypoints = self.extract_keypoints(frame)
        # TODO: นำ keypoints เข้า self.model.predict() เพื่อหา label และ confidence
        return {
            "predicted_label": "สวัสดี (วัยเดียวกันหรืออายุน้อยกว่า)",
            "confidence": 85.0
        }