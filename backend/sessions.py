from time import monotonic

import numpy as np

from .ai_model import SignLanguageModel
from .curriculum import Category, SignWord
from .tracker import ProgressTracker


class SignSession:
    """Own the active word and recognition stream for one lesson or quiz."""

    def __init__(self, ai_model: SignLanguageModel, progress_tracker: ProgressTracker):
        self._model = ai_model
        self._progress = progress_tracker
        self._category: Category | None = None
        self._index = 0
        self._user_ip = ""

    def start(self, category: Category, user_ip: str) -> None:
        if self._category is not None:
            self.close()
        self._category = category
        self._index = 0
        self._user_ip = user_ip

    def close(self) -> None:
        self._model.reset(self)
        self._category = None

    @property
    def current_word(self) -> SignWord | None:
        return self._category.get_word_by_index(self._index) if self._category is not None else None

    def _advance(self) -> SignWord | None:
        self._index += 1
        return self.current_word

    def _recognize(self, frame: np.ndarray, word: SignWord) -> tuple[str, float | None, list, list, float]:
        recognition = self._model.evaluate(frame, monotonic(), word.word_name, self, self._index)
        result = recognition['result']
        score = result['score'] * 100 if result is not None else None
        return (
            recognition['state'],
            score,
            recognition.get('hands', []),
            recognition.get('handSides', []),
            recognition.get('progress', 0),
        )


class LearningSession(SignSession):
    def start_lesson(self, category: Category, user_ip: str) -> None:
        self.start(category, user_ip)

    def jump_to(self, index: int) -> SignWord | None:
        if self._category is not None and 0 <= index < len(self._category.words):
            self._index = index
        return self.current_word

    def evaluate_practice(self, frame: np.ndarray) -> dict:
        word = self.current_word
        if word is None:
            return {"error": "No active word in learning session"}

        state, score, hands, hand_sides, progress = self._recognize(frame, word)
        confidence = score if score is not None else 0.0
        is_pass = (score is not None) and word.check_pass(confidence)
        if is_pass:
            self._progress.save_learned_word(self._user_ip, word.word_id)

        return {
            "wordId": word.word_id,
            "targetWord": word.word_name,
            "confidence": confidence,
            "state": state,
            "progress": progress,
            "hands": hands,
            "handSides": hand_sides,
            "isPass": is_pass,
        }

    def next_word(self) -> SignWord | None:
        return self._advance()

    def is_all_completed(self) -> bool:
        return self.current_word is None


class QuizSession(SignSession):
    def start_quiz(self, category: Category, user_ip: str) -> None:
        self.start(category, user_ip)

    def check_answer(self, frame: np.ndarray) -> dict:
        word = self.current_word
        if word is None:
            return {"error": "No active question in quiz session"}

        state, score, hands, hand_sides, progress = self._recognize(frame, word)
        if score is None:
            status = state.upper()
            message = 'ยกมือให้อยู่ในกรอบ' if status == 'NOHAND' else 'กำลังดูท่า'
        elif not word.check_pass(score):
            status = "LOW_CONFIDENCE"
            message = "กรุณาปรับท่าให้ดีขึ้น"
        else:
            status = "PASSED"
            message = "ถูกต้อง ผ่านเกณฑ์!"
            self._progress.save_quizzed_word(self._user_ip, word.word_id)

        return {
            "wordId": word.word_id,
            "problem": word.word_name,
            "status": status,
            "message": message,
            "confidence": score if score is not None else 0.0,
            "state": state,
            "progress": progress,
            "hands": hands,
            "handSides": hand_sides,
        }

    def next_question(self) -> SignWord | None:
        return self._advance()

    def is_quiz_finished(self) -> bool:
        return self.current_word is None


class LessonSessions:
    """Keep learning and quiz sessions separate within one application."""

    def __init__(self, model: SignLanguageModel, progress: ProgressTracker):
        self._model = model
        self._progress = progress
        self._learning: dict[str, LearningSession] = {}
        self._quizzes: dict[str, QuizSession] = {}

    def start_learning(self, category: Category, user_ip: str) -> LearningSession:
        return self._start(self._learning, LearningSession, category, user_ip)

    def start_quiz(self, category: Category, user_ip: str) -> QuizSession:
        return self._start(self._quizzes, QuizSession, category, user_ip)

    def _start(self, sessions, session_type, category, user_ip):
        previous = sessions.get(user_ip)
        session = session_type(self._model, self._progress)
        session.start(category, user_ip)
        if previous is not None:
            previous.close()
        sessions[user_ip] = session
        return session

    def learning_for(self, user_ip: str) -> LearningSession | None:
        return self._learning.get(user_ip)

    def quiz_for(self, user_ip: str) -> QuizSession | None:
        return self._quizzes.get(user_ip)
        