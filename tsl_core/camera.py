"""Capture and display MediaPipe landmarks from camera frames."""

import math
import sys
import time
from dataclasses import dataclass
from itertools import permutations

import cv2
import mediapipe as mp
import numpy as np
from PIL import Image


POSE_INDICES = (11, 12, 13, 14, 15, 16)
# TSL-51 dataset card lists the face subset in this order.
FACE_INDICES = (105, 70, 300, 334, 61, 291)
CAMERA_TARGET_FPS = 30
LOW_LIGHT_TARGET = 90
LOW_LIGHT_MIN_GAMMA = 0.60
HAND_DETECTION_CONFIDENCE = 0.40
HAND_FIELDS = ('left_hand_landmarks', 'right_hand_landmarks')
HAND_TRACK_MAX_AGE = 0.25
HAND_RETRY_SECONDS = 0.16
MJPG = cv2.VideoWriter_fourcc(*'MJPG')


def create_holistic():
    return mp.solutions.holistic.Holistic(
        model_complexity=1, smooth_landmarks=True,
        min_detection_confidence=0.5, min_tracking_confidence=0.5,
    )


def hand_xy(hand):
    return np.array([(point.x, point.y) for point in hand.landmark], dtype=np.float32)


def duplicate_hand(first, second):
    palm = max(np.linalg.norm(points[9] - points[0]) for points in (first, second))
    # Close wrists are common in two-handed signs. Compare the whole skeleton.
    return np.linalg.norm(first - second, axis=1).mean() < max(0.006, 0.22 * palm)


def extract_coordinates(result):
    """Left hand, right hand, six pose points, six face points -> [54, 3]."""
    coordinates = np.full((54, 3), np.nan, dtype=np.float32)
    for start, landmarks, indices in (
        (0, result.left_hand_landmarks, range(21)),
        (21, result.right_hand_landmarks, range(21)),
        (42, result.pose_landmarks, POSE_INDICES),
        (48, result.face_landmarks, FACE_INDICES),
    ):
        if landmarks is not None:
            for offset, index in enumerate(indices):
                point = landmarks.landmark[index]
                coordinates[start + offset] = (point.x, point.y, point.z)
    return coordinates


@dataclass(frozen=True)
class CapturedFrame:
    image: np.ndarray
    captured_at: float
    landmarks: object

    @property
    def coordinates(self):
        return extract_coordinates(self.landmarks)

    @property
    def has_hands(self):
        return (self.landmarks.left_hand_landmarks is not None
                or self.landmarks.right_hand_landmarks is not None)

    def preview(self, *, show_pose=False):
        frame = self.image.copy()
        drawing = mp.solutions.drawing_utils
        for hand, color in ((self.landmarks.left_hand_landmarks, (60, 230, 90)),
                            (self.landmarks.right_hand_landmarks, (255, 180, 40))):
            drawing.draw_landmarks(
                frame, hand, mp.solutions.hands.HAND_CONNECTIONS,
                drawing.DrawingSpec(color=color, thickness=2, circle_radius=3),
                drawing.DrawingSpec(color=color, thickness=2),
            )
        pose = self.landmarks.pose_landmarks
        if show_pose and pose is not None:
            height, width = frame.shape[:2]
            for a, b in ((11, 12), (11, 13), (13, 15), (12, 14), (14, 16)):
                left, right = pose.landmark[a], pose.landmark[b]
                if min(left.visibility, right.visibility) >= 0.5:
                    cv2.line(frame, (int(left.x * width), int(left.y * height)),
                             (int(right.x * width), int(right.y * height)), (180, 180, 180), 2)
        return Image.fromarray(cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB))


class LandmarkTracker:
    def __init__(self):
        self._holistic = create_holistic()
        self._hands = None
        self._light_level = None
        self._last_hand_search_at = None
        self._search_after = float('-inf')
        self._tracks = [None, None]

    def _assign_hands(self, candidates, slots, pose, now):
        open_sides = [side for side, hand in enumerate(slots) if hand is None]
        if not candidates or not open_sides:
            return
        wrists = [None, None]
        if pose is not None:
            for side, point in enumerate(pose.landmark[15:17]):
                if point.visibility >= 0.6:
                    wrists[side] = np.array((point.x, point.y))
        close_wrists = all(wrist is not None for wrist in wrists) and np.linalg.norm(wrists[0] - wrists[1]) < 0.06
        expected = [None, None]
        shapes = [None, None]
        for side, track in enumerate(self._tracks):
            if track is not None and 0 < now - track[0] <= HAND_TRACK_MAX_AGE:
                stamp, points, velocity = track
                expected[side] = points[0] + np.clip(velocity * (now - stamp), -0.06, 0.06)
                shapes[side] = points - points[0]
        crossing = close_wrists or (
            all(point is not None for point in expected) and np.linalg.norm(expected[0] - expected[1]) < 0.08
        )
        existing = [hand_xy(hand) for hand in slots if hand is not None]
        scores = []
        for hand, hint in candidates:
            points = hand_xy(hand)
            if (points.shape != (21, 2) or not np.isfinite(points).all()
                    or any(duplicate_hand(points, other) for other in existing)):
                continue
            costs = []
            for side in range(2):
                cost = (0.006 if crossing else 0.018) * (side != hint)
                for reference, weight in ((wrists, 0.25 if close_wrists else 1.0), (expected, 0.8)):
                    if any(point is not None for point in reference):
                        anchor = reference[side]
                        cost += weight * (np.linalg.norm(points[0] - anchor) if anchor is not None else 0.06)
                if crossing and all(shape is not None for shape in shapes):
                    cost += 0.55 * np.linalg.norm(points - points[0] - shapes[side], axis=1).mean()
                costs.append(cost)
            if len(open_sides) == 1:
                side = open_sides[0]
                if costs[side] + 0.008 >= costs[1 - side]:
                    continue
            scores.append((hand, points, costs))
        if len(scores) == 2 and duplicate_hand(scores[0][1], scores[1][1]):
            scores = [min(scores, key=lambda item: min(item[2][side] for side in open_sides))]
        if scores:
            count = min(len(scores), len(open_sides))
            hands, sides = min(
                ((hands, sides) for hands in permutations(scores, count) for sides in permutations(open_sides, count)),
                key=lambda pair: sum(hand[2][side] for hand, side in zip(*pair)),
            )
            for (hand, _, _), side in zip(hands, sides):
                slots[side] = hand

    def process(self, frame, captured_at):
        # Brighten the MediaPipe input only, keeping the preview and orientation.
        rgb = self._inference_rgb(frame)
        rgb.flags.writeable = False
        landmarks = self._holistic.process(rgb)
        slots = [None, None]
        candidates = [(hand, side) for side, field in enumerate(HAND_FIELDS)
                      if (hand := getattr(landmarks, field)) is not None]
        self._assign_hands(candidates, slots, landmarks.pose_landmarks, captured_at)
        recovered = False
        if any(hand is None for hand in slots) and captured_at >= self._search_after:
            if self._hands is None:
                self._hands = mp.solutions.hands.Hands(
                    max_num_hands=2, model_complexity=0,
                    min_detection_confidence=HAND_DETECTION_CONFIDENCE, min_tracking_confidence=0.5,
                )
            elif captured_at - self._last_hand_search_at > 0.5:
                # Discard the hand tracker's stale region after a pause.
                self._hands.reset()
            self._last_hand_search_at = captured_at
            detected = self._hands.process(rgb)
            candidates = [(hand, int(label.classification[0].label == 'Left'))
                          for hand, label in zip(detected.multi_hand_landmarks or (), detected.multi_handedness or ())]
            before = sum(hand is not None for hand in slots)
            self._assign_hands(candidates, slots, landmarks.pose_landmarks, captured_at)
            recovered = sum(hand is not None for hand in slots) > before
            # Keep tracking a useful recovery every frame, but throttle unsuccessful searches.
            self._search_after = captured_at if recovered else captured_at + HAND_RETRY_SECONDS
        for side, (field, hand) in enumerate(zip(HAND_FIELDS, slots)):
            setattr(landmarks, field, hand)
            if hand is not None:
                points = hand_xy(hand)
                previous = self._tracks[side]
                elapsed = captured_at - previous[0] if previous is not None else 0
                velocity = (points[0] - previous[1][0]) / elapsed if 0 < elapsed <= HAND_TRACK_MAX_AGE else np.zeros(2)
                self._tracks[side] = (captured_at, points, velocity)
        return CapturedFrame(frame, captured_at, landmarks), recovered

    def _inference_rgb(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        height, width = frame.shape[:2]
        sample = frame[height // 8:height - height // 8:8, width // 8:width - width // 8:8]
        luma = cv2.cvtColor(sample, cv2.COLOR_BGR2GRAY)
        level = float(np.percentile(luma, 70))
        if self._light_level is None:
            self._light_level = level
        else:
            self._light_level += 0.25 * (level - self._light_level)
        if self._light_level < LOW_LIGHT_TARGET:
            gamma = math.log(LOW_LIGHT_TARGET / 255) / math.log(max(self._light_level, 1) / 255)
            gamma = max(LOW_LIGHT_MIN_GAMMA, gamma)
            lut = np.rint(255 * (np.arange(256) / 255) ** gamma).astype(np.uint8)
            rgb = cv2.LUT(rgb, lut)
        return rgb

    def close(self):
        try:
            self._holistic.close()
        finally:
            if self._hands is not None:
                self._hands.close()


class WebcamCapture:
    def __init__(self, camera_index):
        self._camera_index = camera_index
        self._camera = None
        self._tracker = None

    def __enter__(self):
        try:
            self._open_camera()
            self._camera_fps = self._calibrate_camera()
            self._tracker = LandmarkTracker()
            self._fps_start = None
            self._fps_intervals = 0
            self._hand_frames = 0
            self._recovered_frames = 0
        except BaseException:
            self._close()
            raise
        return self

    def _open_camera(self, *, request_fps=True):
        self._camera = cv2.VideoCapture(self._camera_index, cv2.CAP_DSHOW)
        if not self._camera.isOpened():
            self._camera.release()
            self._camera = None
            self._camera = cv2.VideoCapture(self._camera_index)
        if not self._camera.isOpened():
            raise RuntimeError(f'เปิดกล้องหมายเลข {self._camera_index} ไม่ได้ '
                               'ลองปิดแอปที่ใช้กล้อง หรือเปลี่ยน --camera 1')
        self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if request_fps:
            self._camera.set(cv2.CAP_PROP_FPS, CAMERA_TARGET_FPS)

    def _reopen_camera(self, *, request_fps):
        camera, self._camera = self._camera, None
        camera.release()
        self._open_camera(request_fps=request_fps)

    def _probe_camera(self):
        # Measure camera delivery before MediaPipe and the window can slow it down.
        first_frame_at = None
        for index in range(8):
            ok, frame = self._camera.read()
            if not ok:
                return None, None
            now = time.perf_counter()
            if first_frame_at is None:
                first_frame_at = now
            elif now - first_frame_at >= 0.75:
                break
        elapsed = now - first_frame_at
        return (index / elapsed if elapsed > 0 else None), frame.shape[:2]

    def _calibrate_camera(self):
        fps, frame_size = self._probe_camera()
        if frame_size is None:
            self._reopen_camera(request_fps=False)
            return self._probe_camera()[0]
        if fps is None or fps >= CAMERA_TARGET_FPS * 0.9:
            return fps
        current_format = self._camera.get(cv2.CAP_PROP_FOURCC)
        if current_format <= 0 or current_format == MJPG:
            return fps

        height, width = frame_size
        if not self._camera.set(cv2.CAP_PROP_FOURCC, MJPG):
            return fps
        self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self._camera.set(cv2.CAP_PROP_FPS, CAMERA_TARGET_FPS)
        candidate_fps, candidate_size = self._probe_camera()
        if (candidate_size == frame_size and candidate_fps is not None
                and candidate_fps >= fps + 2
                and self._camera.get(cv2.CAP_PROP_FOURCC) == MJPG):
            return candidate_fps
        # Reopen the original mode if the driver rejected or slowed the stream.
        self._reopen_camera(request_fps=True)
        return self._probe_camera()[0]

    def _report_fps(self, frame, recovered):
        if self._fps_start is None:
            self._fps_start = frame.captured_at
            return
        self._fps_intervals += 1
        self._hand_frames += frame.has_hands
        self._recovered_frames += recovered
        elapsed = frame.captured_at - self._fps_start
        if elapsed >= 5:
            fps = self._fps_intervals / elapsed
            camera_fps = f'{self._camera_fps:.1f}' if self._camera_fps is not None else 'n/a'
            print(f'Webcam FPS: camera at startup {camera_fps} | MediaPipe input {fps:.1f} | '
                  f'target {CAMERA_TARGET_FPS} | hands {self._hand_frames}/{self._fps_intervals} | '
                  f'recovered {self._recovered_frames}', file=sys.stderr, flush=True)
            self._fps_start = frame.captured_at
            self._fps_intervals = 0
            self._hand_frames = 0
            self._recovered_frames = 0

    def read(self):
        ok, frame = self._camera.read()
        if not ok:
            raise RuntimeError('อ่านภาพจากกล้องไม่ได้ โปรดตรวจสายกล้องหรือแอปที่ใช้งานกล้อง')
        captured, recovered = self._tracker.process(frame, time.perf_counter())
        self._report_fps(captured, recovered)
        return captured

    def __exit__(self, exc_type, exc_value, traceback):
        self._close()

    def _close(self):
        camera, self._camera = self._camera, None
        tracker, self._tracker = self._tracker, None
        try:
            if camera is not None:
                camera.release()
        finally:
            if tracker is not None:
                tracker.close()
