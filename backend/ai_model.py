import csv
from collections import deque
from pathlib import Path
from threading import Lock
from time import monotonic

import numpy as np
import torch
import cv2

from webcam_demo.camera import LandmarkTracker
from webcam_demo.sign_catalog import SignCatalog
from webcam_demo.tsl_inference import SignPredictor


MODEL_DIR = Path(__file__).resolve().parents[1] / 'bundle' / 'tsl51_finger_geometry_bundle'
WINDOW_SECONDS = 2.0
PREDICT_EVERY = 0.3
GAP_RESET = 0.6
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
    def __init__(self, model_dir=MODEL_DIR):
        torch.set_num_threads(min(torch.get_num_threads(), 4))
        cv2.setNumThreads(1)
        self.predictor = SignPredictor(model_dir)
        self.predictor.validate_webcam_model()
        self.groups = SignCatalog(self.predictor.metadata).grouped_classes()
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
                        self._streams.pop(key).tracker.close()
                    finally:
                        stream.lock.release()
            if sid not in self._streams:
                self._streams[sid] = RecognitionStream()
            stream = self._streams[sid]
            stream.lock.acquire()
            stream.used_at = used_at
        try:
            return stream.process(image, now, self.targets[word], epoch, self.predictor)
        finally:
            stream.lock.release()

    def reset(self, sid):
        with self._lock:
            stream = self._streams.pop(sid, None)
            if stream is not None:
                with stream.lock:
                    stream.tracker.close()

    def close(self):
        for sid in list(self._streams):
            self.reset(sid)


class RecognitionStream:
    def __init__(self):
        self.tracker = LandmarkTracker()
        self.lock = Lock()
        self.used_at = monotonic()
        self.samples = deque(maxlen=120)
        self.last_frame = None
        self.last_epoch = None
        self.reset()

    def reset(self):
        self.samples.clear()
        self.last_hand = None
        self.last_predict = float('-inf')
        self.result = None

    def process(self, image, now, target, epoch, predictor):
        key = (epoch, target['index'])
        if self.last_frame is not None and (now <= self.last_frame or (self.last_epoch and epoch < self.last_epoch[0])):
            return {'hands': [], 'state': 'collecting', 'progress': 0, 'result': None}
        if key != self.last_epoch or (self.last_frame is not None and now - self.last_frame > GAP_RESET):
            self.reset()
        self.last_epoch = key
        self.last_frame = now
        frame, _ = self.tracker.process(image, now)
        hands, hand_sides = [], []
        for side, hand in enumerate((frame.landmarks.left_hand_landmarks, frame.landmarks.right_hand_landmarks)):
            if hand is not None:
                hands.append([[round(point.x, 4), round(point.y, 4)] for point in hand.landmark])
                hand_sides.append(side)
        if hands:
            self.last_hand = now
        if self.last_hand is None or now - self.last_hand > GAP_RESET:
            self.reset()
            return {'hands': [], 'state': 'nohand', 'progress': 0, 'result': None}

        self.samples.append((now, frame.coordinates))
        while len(self.samples) > 2 and self.samples[1][0] <= now - WINDOW_SECONDS:
            self.samples.popleft()
        elapsed = now - self.samples[0][0]
        if elapsed >= WINDOW_SECONDS and now - self.last_predict >= PREDICT_EVERY:
            stamps, coordinates = zip(*self.samples)
            stamps = np.array(stamps) - stamps[0]
            sequence = bridge_hand_gaps(np.stack(coordinates), stamps)
            prediction = predictor.predict_landmarks(sequence, stamps * 1000)
            self.result = {'target': target['thai'], 'score': prediction['probabilities'][target['index']]}
            self.last_predict = now
        return {
            'hands': hands, 'handSides': hand_sides, 'state': 'predicted' if self.result is not None else 'collecting',
            'progress': min(elapsed / WINDOW_SECONDS, 1), 'result': self.result,
        }
