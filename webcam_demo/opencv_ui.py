"""Webcam window for computers where the optional Tk DLLs cannot load."""

import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .webcam_app import WebcamApp


class OpenCVWebcamApp(WebcamApp):
    WINDOW = 'Thai Sign Language - Space: reset/start | Esc: quit'

    def __init__(self, capture, session):
        super().__init__(capture, session)
        font_path = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts' / 'tahoma.ttf'
        try:
            self._font = ImageFont.truetype(str(font_path), 20)
        except OSError:
            self._font = ImageFont.load_default(size=20)

    def _display(self, frame):
        preview = frame.preview()
        canvas = Image.new('RGB', (preview.width + 430, max(preview.height, 620)), '#19232b')
        canvas.paste(preview, (0, 0))
        draw = ImageDraw.Draw(canvas)
        x, y = preview.width + 16, 16
        lines = ['Thai Sign Language', 'Space: reset / start trial', 'Esc: quit']
        target = self._session.target
        if target is not None:
            lines.append(f"Target: {target['thai']}")
        view = self._session.view
        if self._session.score_only:
            lines.extend((view.status, view.test_result))
        else:
            lines.extend((view.word, view.confidence, view.sign_id, view.status, view.timing,
                          view.test_result, view.test_summary))
        for text in lines:
            # Wrap by rendered width, including Thai text without spaces.
            for paragraph in text.split('\n'):
                line = ''
                for character in paragraph:
                    if line and draw.textlength(line + character, font=self._font) > 395:
                        draw.text((x, y), line, font=self._font, fill='white')
                        y += 28
                        line = ''
                    line += character
                draw.text((x, y), line, font=self._font, fill='white')
                y += 28
            y += 8
        cv2.imshow(self.WINDOW, cv2.cvtColor(np.asarray(canvas), cv2.COLOR_RGB2BGR))

    def run(self):
        try:
            # Validate the window backend before requesting camera access.
            cv2.namedWindow(self.WINDOW, cv2.WINDOW_NORMAL)
            with self._capture:
                while True:
                    self._update_frame('OpenCV preview')
                    key = cv2.waitKey(10) & 0xff
                    if key == 27 or cv2.getWindowProperty(self.WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        break
                    if key == 32:
                        self._reset()
        finally:
            cv2.destroyAllWindows()
