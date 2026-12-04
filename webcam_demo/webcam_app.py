"""Common frame pipeline for the webcam window implementations."""

import time
from abc import ABC, abstractmethod


class WebcamApp(ABC):
    def __init__(self, capture, session):
        self._capture = capture
        self._session = session
        self._preview_shown = False

    @abstractmethod
    def run(self):
        """Run the window's event loop."""

    @abstractmethod
    def _display(self, frame):
        """Render the frame alongside the current session state."""

    def _reset(self):
        self._session.reset(time.perf_counter())

    def _update_frame(self, preview_name):
        frame = self._capture.read()
        self._session.update(frame)
        self._display(frame)
        if not self._session.score_only and not self._preview_shown:
            height, width = frame.image.shape[:2]
            print(f'Webcam active: {width}x{height}, MediaPipe processed, {preview_name} displayed', flush=True)
            self._preview_shown = True
