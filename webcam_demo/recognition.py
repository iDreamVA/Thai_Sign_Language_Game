"""Recognition modes and their shared view state."""

import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass

import numpy as np

from tsl_core.config import GAP_RESET, PREDICT_EVERY

from .lesson_scoring import InsufficientTracking


@dataclass
class RecognitionStatus:
    status: str = 'กำลังเปิดกล้อง...'
    word: str = 'รอเริ่มทำท่า'
    confidence: str = 'ความมั่นใจ — %'
    confidence_percent: float = 0
    sign_id: str = ''
    timing: str = ''
    test_result: str = ''
    test_summary: str = ''


class RecognitionSession(ABC):
    score_only = False
    is_lesson = False

    def __init__(self, predictor, seconds, target=None):
        self._predictor = predictor
        self.seconds = seconds
        self.target = target
        self.view = RecognitionStatus()

    @abstractmethod
    def reset(self, now):
        """Handle a request to reset or start the next trial."""

    @abstractmethod
    def update(self, frame):
        """Update the session and its view state from a captured frame."""

    def _clear_prediction(self):
        self.view.word = 'รอเริ่มทำท่า'
        self.view.confidence = 'ความคล้ายต้นฉบับ — %' if self.is_lesson else 'ความมั่นใจ — %'
        self.view.confidence_percent = 0
        self.view.sign_id = ''

    def _show_prediction(self, prediction):
        if prediction['rejected_low_confidence']:
            self.view.word = 'ยังไม่มั่นใจ'
            self.view.sign_id = f"คำที่ใกล้ที่สุด {prediction['raw_sign_id']}"
        else:
            self.view.word = prediction['thai']
            self.view.sign_id = prediction['sign_id']
        confidence = prediction['raw_confidence'] * 100
        self.view.confidence = f'ความมั่นใจ {confidence:.1f}%'
        self.view.confidence_percent = confidence


class LiveRecognitionSession(RecognitionSession):
    def __init__(self, predictor, seconds, category_sign_ids=None):
        super().__init__(predictor, seconds)
        self._category_sign_ids = None if category_sign_ids is None else frozenset(category_sign_ids)
        self._samples = deque()
        self._last_frame_time = None
        self._last_hand_time = None
        self._last_prediction_time = 0.0
        self._last_reported_word = None

    def reset(self, now):
        self._samples.clear()
        self._last_hand_time = None
        self._clear_prediction()
        self.view.status = 'ยกมือแล้วเริ่มทำท่าใหม่'

    def update(self, frame):
        now = frame.captured_at
        if self._last_frame_time is not None and now - self._last_frame_time > GAP_RESET:
            self._samples.clear()
            self._clear_prediction()
        self._last_frame_time = now
        if frame.has_hands:
            self._last_hand_time = now
        if self._last_hand_time is None or now - self._last_hand_time > GAP_RESET:
            self._samples.clear()
            self._clear_prediction()
            self.view.status = 'ยังไม่พบมือ ยกมือให้อยู่ในภาพ'
            return
        self._samples.append((now, frame.coordinates))
        while len(self._samples) > 2 and self._samples[1][0] < now - self.seconds:
            self._samples.popleft()
        elapsed = now - self._samples[0][0]
        self.view.status = f'กำลังเก็บท่า {min(elapsed, self.seconds):.1f} / {self.seconds:g} วินาที'
        if elapsed >= self.seconds and now - self._last_prediction_time >= PREDICT_EVERY:
            self._predict()
            self._last_prediction_time = now

    def _predict(self):
        stamps = np.array([sample[0] for sample in self._samples])
        coordinates = np.stack([sample[1] for sample in self._samples])
        started = time.perf_counter()
        prediction = self._predictor.predict_landmarks(coordinates, (stamps - stamps[0]) * 1000)
        self._show_prediction(prediction)
        self.view.status = 'ทำนายจากช่วงท่าล่าสุด ทำท่าถัดไปได้เลย'
        sample_fps = (len(stamps) - 1) / (stamps[-1] - stamps[0])
        self.view.timing = f'จับภาพ {sample_fps:.1f} FPS · LSTM {(time.perf_counter() - started) * 1000:.0f} ms'

    def _clear_prediction(self):
        super()._clear_prediction()
        self._last_reported_word = None

    def _show_prediction(self, prediction):
        if self._category_sign_ids is not None:
            if prediction['raw_sign_id'] not in self._category_sign_ids:
                self._clear_prediction()
                self.view.word = 'ไม่พบคำในหมวดนี้'
                return
            word = None if prediction['rejected_low_confidence'] else prediction['thai']
            if word is not None and word != self._last_reported_word:
                confidence = prediction['raw_confidence'] * 100
                print(f'ทำนาย {word} | มั่นใจ {confidence:.1f}%', flush=True)
            self._last_reported_word = word
        super()._show_prediction(prediction)


class WordTestSession(RecognitionSession):
    def __init__(self, predictor, word_test, *, score_only=False, lesson_scorer=None):
        super().__init__(predictor, word_test.seconds, word_test.target)
        self._word_test = word_test
        self._lesson_scorer = lesson_scorer
        self.is_lesson = lesson_scorer is not None
        self.score_only = score_only
        self._clear_prediction()
        if not self.score_only:
            self.view.test_summary = word_test.summary() if lesson_scorer is None else ''

    def reset(self, now):
        test = self._word_test
        if not test.active and not test.complete:
            self._clear_prediction()
            self.view.test_result = ''
            test.start(now)

    def update(self, frame):
        test = self._word_test
        state, elapsed = test.capture(frame.captured_at, frame.coordinates)
        if state == 'idle':
            if test.complete:
                self.view.status = f'ครบ {test.trials} รอบแล้ว ปิดหน้าต่างเพื่อเปลี่ยนคำในเทอร์มินัล'
            else:
                self.view.status = 'กด Space เพื่อเริ่มรอบ มีเวลาเตรียมตัว 1.5 วินาที'
        elif state == 'countdown':
            self.view.status = f'เตรียมทำท่า {test.target["thai"]} ใน {elapsed:.1f} วินาที'
        elif state == 'recording':
            self.view.status = f'กำลังจับท่า {elapsed:.1f}/{test.seconds:g} วินาที'
        elif state == 'invalid':
            self.view.status = 'จับภาพไม่ครบหรือไม่พบมือ รอบนี้ยังไม่นับ กด Space เพื่อลองใหม่'
            self.view.test_result = 'ภาพไม่ครบหรือไม่พบมือ รอบนี้ยังไม่นับ'
        elif state == 'ready':
            self._finish_trial()

    def _finish_trial(self):
        if self._lesson_scorer is not None:
            self._finish_lesson()
            return
        test = self._word_test
        prediction = test.predict(self._predictor)
        row = test.save_result(prediction)
        score = f"{row['target_probability'] * 100:.1f}%"
        if self.score_only:
            self.view.test_result = score
            print(score, flush=True)
            return
        self._show_prediction(prediction)
        verdict = 'ตรงคำเป้าหมาย' if row['matched'] else 'ทายไม่ตรงคำเป้าหมาย'
        self.view.test_result = f'{verdict}\nคะแนนคำเป้าหมาย {score}'
        self.view.test_summary = test.summary()
        self.view.status = 'บันทึกผลรอบนี้แล้ว กด Space เพื่อทดสอบรอบถัดไป'
        print(f"รอบ {row['trial']}/{test.trials} | เป้าหมาย {row['target_thai']} | "
              f"ทำนาย {row['predicted_thai']} | มั่นใจ {row['top_confidence'] * 100:.1f}% | "
              f"{verdict} | {self.view.test_summary}", flush=True)
        print(f'ผลทดสอบ {test.path}', flush=True)

    def _finish_lesson(self):
        test = self._word_test
        try:
            result = self._lesson_scorer.score(test.target['sign_id'], *test.landmark_sequence())
        except InsufficientTracking as exc:
            self.view.test_result = ''
            self.view.status = str(exc)
            return
        row = test.save_lesson_result(result)
        similarity = f'{result.similarity:.1f}%'
        if self.score_only:
            self.view.test_result = similarity
            self.view.status = 'กด Space เพื่อฝึกรอบถัดไป'
            print(similarity, flush=True)
            return
        self.view.word = test.target['thai']
        self.view.sign_id = test.target['sign_id']
        self.view.confidence = f'ความคล้ายต้นฉบับ {similarity}'
        self.view.confidence_percent = result.similarity
        verdict = 'ใกล้เคียงท่าอ้างอิง' if result.within_cutoff else 'ลองเทียบท่ากับต้นฉบับอีกครั้ง'
        self.view.test_result = f'{verdict}\nความคลาดเคลื่อนรูปมือ {result.handshape_error:.2f} · ตำแหน่ง {result.position_error:.2f}'
        self.view.test_summary = f'ฝึก {row["trial"]}/{test.trials} รอบ'
        self.view.status = 'บันทึกผลรอบนี้แล้ว กด Space เพื่อฝึกรอบถัดไป'
        print(f'{test.target["thai"]} | ความคล้ายต้นฉบับ {similarity} | {verdict}', flush=True)
