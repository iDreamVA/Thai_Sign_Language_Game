"""Capture and display MediaPipe landmarks from the webcam."""

import math
import sys
import time
from dataclasses import dataclass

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
MJPG = cv2.VideoWriter_fourcc(*'MJPG')


def create_holistic():
    return mp.solutions.holistic.Holistic(
        model_complexity=1, smooth_landmarks=True,
        min_detection_confidence=0.5, min_tracking_confidence=0.5,
    )


def fill_missing_hands(landmarks, detected):
    """Fill missing Holistic hand slots using detections from the unmirrored frame."""
    fields = {'Right': 'left_hand_landmarks', 'Left': 'right_hand_landmarks'}
    candidates = zip(detected.multi_hand_landmarks or (), detected.multi_handedness or ())
    recovered = False
    for hand, classification in sorted(candidates, key=lambda item: item[1].classification[0].score,
                                       reverse=True):
        label = classification.classification[0].label
        field = fields[label]
        if getattr(landmarks, field) is not None:
            continue

        # A mislabeled detection can be the same hand that Holistic already found.
        other_field = fields['Left' if label == 'Right' else 'Right']
        other = getattr(landmarks, other_field)
        if other is not None and all(
            math.hypot(hand.landmark[i].x - other.landmark[i].x,
                       hand.landmark[i].y - other.landmark[i].y) < 0.04
            for i in (0, 9)
        ):
            continue
        setattr(landmarks, field, hand)
        recovered = True
    return recovered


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


class WebcamCapture:
    def __init__(self, camera_index):
        self._camera_index = camera_index
        self._camera = None
        self._holistic = None
        self._hands = None

    def __enter__(self):
        try:
            self._open_camera()
            self._camera_fps = self._calibrate_camera()
            self._holistic = create_holistic()
            self._light_level = None
            self._last_hand_search_at = None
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
        captured_at = time.perf_counter()
        # Brighten the MediaPipe input only. Keep the original preview and orientation.
        rgb = self._inference_rgb(frame)
        rgb.flags.writeable = False
        landmarks = self._holistic.process(rgb)
        recovered = False
        if landmarks.left_hand_landmarks is None or landmarks.right_hand_landmarks is None:
            if self._hands is None:
                # Search the whole frame, including when Holistic lost the body.
                self._hands = mp.solutions.hands.Hands(
                    max_num_hands=2, model_complexity=0,
                    min_detection_confidence=HAND_DETECTION_CONFIDENCE, min_tracking_confidence=0.5,
                )
            elif captured_at - self._last_hand_search_at > 0.5:
                # MediaPipe's tracker sees process calls, so discard a stale hand ROI after a pause.
                self._hands.reset()
            self._last_hand_search_at = captured_at
            recovered = fill_missing_hands(landmarks, self._hands.process(rgb))
        captured = CapturedFrame(frame, captured_at, landmarks)
        self._report_fps(captured, recovered)
        return captured

    def __exit__(self, exc_type, exc_value, traceback):
        self._close()

    def _close(self):
        camera, self._camera = self._camera, None
        holistic, self._holistic = self._holistic, None
        hands, self._hands = self._hands, None
        try:
            if camera is not None:
                camera.release()
        finally:
            try:
                if holistic is not None:
                    holistic.close()
            finally:
                if hands is not None:
                    hands.close()
