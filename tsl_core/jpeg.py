from io import BytesIO

import cv2
import numpy as np
from PIL import Image


MAX_JPEG_BYTES = 300_000
MAX_JPEG_SIDE = 1280
INVALID_JPEG = (OSError, ValueError, Image.DecompressionBombError)


def decode_bgr_jpeg(data: bytes | bytearray) -> np.ndarray:
    if not 0 < len(data) <= MAX_JPEG_BYTES:
        raise ValueError('Invalid JPEG size')
    with Image.open(BytesIO(data), formats=('JPEG',)) as image:
        if max(image.size) > MAX_JPEG_SIDE:
            raise ValueError(f'JPEG sides must be at most {MAX_JPEG_SIDE} pixels')
        return cv2.cvtColor(np.asarray(image.convert('RGB')), cv2.COLOR_RGB2BGR)
