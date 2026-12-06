import csv
from collections import deque
from pathlib import Path
from threading import Lock
from time import monotonic

import cv2
import numpy as np

from tsl_core.camera import LandmarkTracker
from tsl_core.config import DEFAULT_MODEL_DIR, GAP_RESET, PREDICT_EVERY, WINDOW_SECONDS
from tsl_core.inference import SignPredictor
from tsl_core.sign_catalog import SignCatalog


STREAM_TIMEOUT = 120
MAX_HAND_GAP = 0.15


def bridge_hand_gaps(coordinates, stamps):
    """Repair brief, bracketed dropouts for the same hand before resampling."""
    for side in (slice(0, 21), slice(21, 42)):
        hand = coordinates[:, side]
        seen = np.flatnonzero(np.isfinite(hand).all(axis=(1, 2)))
        for left, right in zip(seen, seen[1:]):
            span = stamps[right] - stamps[left]
            if right == left + 1 or span > MAX_HAND_GAP:
                continue
            if np.linalg.norm(hand[right, 0, :2] - hand[left, 0, :2]) > 0.08:
                continue
            fraction = (stamps[left + 1:right] - stamps[left]) / span
            hand[left + 1:right] = hand[left] + fraction[:, None, None] * (hand[right] - hand[left])
    return coordinates


class SignLanguageModel:
    def __init__(self, model_dir=DEFAULT_MODEL_DIR):
        cv2.setNumThreads(1)
        self._predictor = SignPredictor(model_dir)
        self.groups = SignCatalog(self._predictor.metadata).grouped_classes()
        report = Path(model_dir) / 'tsl51_user_per_class.csv'
        f1 = {}
        if report.is_file():
            with report.open(encoding='utf-8-sig', newline='') as source:
                f1 = {row['sign_id']: float(row['f1']) for row in csv.DictReader(source)}
        self.targets = {}
        for group in self.groups.values():
            for item in group:
                word = item['thai']
                previous = self.targets.get(word)
                if previous is None or f1.get(item['sign_id'], 0) > f1.get(previous['sign_id'], 0):
                    self.targets[word] = item
        self._streams = {}
        self._lock = Lock()

    def evaluate(self, image, now, word, sid, epoch):
        with self._lock:
            used_at = monotonic()
            for key, stream in list(self._streams.items()):
                if used_at - stream.used_at > STREAM_TIMEOUT and stream.lock.acquire(blocking=False):
                    try:
                        self._streams.pop(key).close()
                    finally:
                        stream.lock.release()
            if sid not in self._streams:
                self._streams[sid] = RecognitionStream(self._predictor)
            stream = self._streams[sid]
            stream.lock.acquire()
            stream.used_at = used_at
        try:
            return stream.process(image, now, self.targets[word], epoch)
        finally:
            stream.lock.release()

    def reset(self, sid):
        with self._lock:
            stream = self._streams.pop(sid, None)
            if stream is not None:
                with stream.lock:
                    stream.close()

    def close(self):
        for sid in list(self._streams):
            self.reset(sid)


class RecognitionStream:
    """Own timestamped observations and the tracker for one live stream."""

    def __init__(self, predictor: SignPredictor):
        self._tracker = LandmarkTracker()
        self._predictor = predictor
        self.lock = Lock()
        self.used_at = monotonic()
        self._samples = deque(maxlen=120)
        self._last_frame = None
        self._last_epoch = None
        self._reset_window()

    def close(self):
        self._tracker.close()

    def _reset_window(self):
        self._samples.clear()
        self._last_hand = None
        self._last_predict = float('-inf')
        self._result = None

    def process(self, image, now, target, epoch):
        key = (epoch, target['index'])
        if self._last_frame is not None and (now <= self._last_frame or epoch < self._last_epoch[0]):
            return {'hands': [], 'state': 'collecting', 'progress': 0, 'result': None}
        if key != self._last_epoch or (self._last_frame is not None and now - self._last_frame > GAP_RESET):
            self._reset_window()
        self._last_frame, self._last_epoch = now, key
        frame, _ = self._tracker.process(image, now)
        hands, hand_sides = [], []
        for side, hand in enumerate((frame.landmarks.left_hand_landmarks, frame.landmarks.right_hand_landmarks)):
            if hand is not None:
                hands.append([[round(point.x, 4), round(point.y, 4)] for point in hand.landmark])
                hand_sides.append(side)
        if hands:
            self._last_hand = now
        if self._last_hand is None or now - self._last_hand > GAP_RESET:
            self._reset_window()
            return {'hands': [], 'state': 'nohand', 'progress': 0, 'result': None}

        self._samples.append((now, frame.coordinates))
        while len(self._samples) > 2 and self._samples[1][0] <= now - WINDOW_SECONDS:
            self._samples.popleft()
        elapsed = now - self._samples[0][0]
        if elapsed >= WINDOW_SECONDS and now - self._last_predict >= PREDICT_EVERY:
            stamps, coordinates = zip(*self._samples)
            stamps = np.array(stamps) - stamps[0]
            sequence = bridge_hand_gaps(np.stack(coordinates), stamps)
            prediction = self._predictor.predict_landmarks(sequence, stamps * 1000)
            self._result = {'target': target['thai'], 'score': prediction['probabilities'][target['index']]}
            self._last_predict = now
        return {
            'hands': hands, 'handSides': hand_sides, 'state': 'predicted' if self._result is not None else 'collecting',
            'progress': min(elapsed / WINDOW_SECONDS, 1), 'result': self._result,
        }
