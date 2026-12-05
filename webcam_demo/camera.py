"""Capture and display MediaPipe landmarks from the webcam."""

import time
from dataclasses import dataclass

import cv2
import mediapipe as mp
import numpy as np
from PIL import Image


POSE_INDICES = (11, 12, 13, 14, 15, 16)
# TSL-51 dataset card lists the face subset in this order.
FACE_INDICES = (105, 70, 300, 334, 61, 291)


def create_holistic():
    return mp.solutions.holistic.Holistic(
        model_complexity=1, smooth_landmarks=True,
        min_detection_confidence=0.5, min_tracking_confidence=0.5,
    )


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

    def __enter__(self):
        try:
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
            self._holistic = create_holistic()
        except BaseException:
            self._close()
            raise
        return self

    def read(self):
        ok, frame = self._camera.read()
        if not ok:
            raise RuntimeError('อ่านภาพจากกล้องไม่ได้ โปรดตรวจสายกล้องหรือแอปที่ใช้งานกล้อง')
        captured_at = time.perf_counter()
        # Infer from the original image and mirror the preview separately.
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        return CapturedFrame(frame, captured_at, self._holistic.process(rgb))

    def __exit__(self, exc_type, exc_value, traceback):
        self._close()

    def _close(self):
        camera, self._camera = self._camera, None
        holistic, self._holistic = self._holistic, None
        try:
            if camera is not None:
                camera.release()
        finally:
            if holistic is not None:
                holistic.close()
