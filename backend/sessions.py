from typing import Dict, Optional
import numpy as np
from .ai_model import SignLanguageModel
from .curriculum import Category, SignWord
from .tracker import ProgressTracker


class LearningSession:
    """คลาสควบคุมหน้าเรียน (Learning) ตรวจเกณฑ์ >= 50% และบันทึก IP"""
    def __init__(self, ai_model: SignLanguageModel, progress_tracker: ProgressTracker):
        self.current_category: Optional[Category] = None
        self.current_index: int = 0
        self.ai_model: SignLanguageModel = ai_model
        self.user_ip: str = ""
        self.progress_tracker: ProgressTracker = progress_tracker

    def start_lesson(self, category: Category, user_ip: str) -> None:
        self.current_category = category
        self.current_index = 0
        self.user_ip = user_ip

    def evaluate_practice(self, frame: np.ndarray) -> Dict[str, any]:
        if not self.current_category or self.is_all_completed():
            return {"error": "No active word in learning session"}

        target_word = self.current_category.get_word_by_index(self.current_index)
        prediction = self.ai_model.predict(frame)

        is_correct = (prediction["predicted_label"] == target_word.word_name)
        is_pass = is_correct and target_word.check_pass(prediction["confidence"])

        if is_pass:
            self.progress_tracker.save_learned_word(self.user_ip, target_word.word_id)

        return {
            "wordId": target_word.word_id,
            "targetWord": target_word.word_name,
            "confidence": prediction["confidence"],
            "isPass": is_pass
        }

    def next_word(self) -> Optional[SignWord]:
        self.current_index += 1
        if not self.is_all_completed():
            return self.current_category.get_word_by_index(self.current_index)
        return None

    def is_all_completed(self) -> bool:
        if not self.current_category:
            return True
        return self.current_index >= len(self.current_category.get_words())


class QuizSession:
    """คลาสควบคุมหน้าทดสอบ (Quiz) แยกผลลัพธ์ 3 กรณี และบันทึก IP รายคำ"""
    def __init__(self, ai_model: SignLanguageModel, progress_tracker: ProgressTracker):
        self.current_category: Optional[Category] = None
        self.current_index: int = 0
        self.ai_model: SignLanguageModel = ai_model
        self.user_ip: str = ""
        self.progress_tracker: ProgressTracker = progress_tracker

    def start_quiz(self, category: Category, user_ip: str) -> None:
        self.current_category = category
        self.current_index = 0
        self.user_ip = user_ip

    def check_answer(self, frame: np.ndarray) -> Dict[str, any]:
        if not self.current_category or self.is_quiz_finished():
            return {"error": "No active question in quiz session"}

        target_word = self.current_category.get_word_by_index(self.current_index)
        prediction = self.ai_model.predict(frame)

        if prediction["predicted_label"] != target_word.word_name:
            status = "WRONG_SIGN"
            message = "ทำผิดท่า กรุณาลองใหม่อีกครั้ง"
        elif not target_word.check_pass(prediction["confidence"]):
            status = "LOW_CONFIDENCE"
            message = "กรุณาปรับท่าให้ดีขึ้น"
        else:
            status = "PASSED"
            message = "ถูกต้อง ผ่านเกณฑ์!"
            self.progress_tracker.save_quizzed_word(self.user_ip, target_word.word_id)

        return {
            "wordId": target_word.word_id,
            "problem": target_word.word_name,
            "status": status,
            "message": message,
            "confidence": prediction["confidence"]
        }

    def next_question(self) -> Optional[SignWord]:
        self.current_index += 1
        if not self.is_quiz_finished():
            return self.current_category.get_word_by_index(self.current_index)
        return None

    def is_quiz_finished(self) -> bool:
        if not self.current_category:
            return True
        return self.current_index >= len(self.current_category.get_words())