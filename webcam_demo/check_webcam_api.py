"""Smoke-test the separate webcam demo server with generated JPEG frames."""

import base64
import json
import re
import sys
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image
from websockets.exceptions import ConnectionClosedError
from websockets.sync.client import connect

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

BASE_URL = "http://127.0.0.1:8001"
PREVIEW_URL = "ws://127.0.0.1:8001/api/v1/preview"


def call(path, payload=None):
    request = Request(BASE_URL + path)
    if payload is not None:
        request.data = json.dumps(payload).encode("utf-8")
        request.add_header("Content-Type", "application/json")
    try:
        with urlopen(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)


def check_preview():
    image = Image.new("RGB", (64, 48), "red")
    image.paste("blue", (32, 0, 64, 48))
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    with connect(PREVIEW_URL, origin=BASE_URL, open_timeout=10) as socket:
        for _ in range(2):
            socket.send(buffer.getvalue())
            with Image.open(BytesIO(socket.recv(timeout=15))) as preview:
                assert preview.format == "JPEG" and preview.size == image.size
                assert preview.getpixel((8, 24))[2] > 200 and preview.getpixel((56, 24))[0] > 200
        socket.send(b"invalid JPEG")
        try:
            socket.recv(timeout=10)
        except ConnectionClosedError as error:
            assert error.rcvd.code == 1007
        else:
            raise AssertionError("Preview accepted an invalid JPEG")


def check_hand_overlay():
    from mediapipe.framework.formats.landmark_pb2 import NormalizedLandmark, NormalizedLandmarkList

    from tsl_core.camera import CapturedFrame
    from webcam_demo.webcam_api import render_preview

    hand = NormalizedLandmarkList(landmark=[
        NormalizedLandmark(x=0.15 + index * 0.01, y=0.3 + (index % 5) * 0.07)
        for index in range(21)
    ])
    pose = NormalizedLandmarkList(landmark=[
        NormalizedLandmark(x=0.64 + (index % 4) * 0.07, y=0.26 + ((index // 2) % 5) * 0.1, visibility=1)
        for index in range(33)
    ])
    landmarks = SimpleNamespace(left_hand_landmarks=hand, right_hand_landmarks=None, pose_landmarks=pose)
    tracker = SimpleNamespace(process=lambda image, timestamp: (CapturedFrame(image, timestamp, landmarks), False))
    buffer = BytesIO()
    Image.new("RGB", (180, 120)).save(buffer, format="JPEG")
    with Image.open(BytesIO(render_preview(tracker, buffer.getvalue()))) as preview:
        assert preview.crop((0, 0, 90, 120)).getbbox() is None
        right_half = preview.crop((90, 0, 180, 120))
        green_pixels = sum(green > 120 and green > red + 50 and green > blue + 50
                           for red, green, blue in right_half.getdata())
    assert green_pixels > 10


def main():
    assert call("/health") == (200, {"status": "ready"})
    status, model = call("/api/v1/model")
    assert status == 200 and len(model["classes"]) == 52
    assert re.fullmatch(r"[0-9a-f]{64}", model["model_sha256"])
    assert model["classes"][model["null_index"]]["sign_id"] == "null_act"
    status, schema = call("/openapi.json")
    assert status == 200 and "post" in schema["paths"]["/api/v1/predict"]
    with urlopen(BASE_URL + "/", timeout=15) as response:
        assert response.headers.get_content_type() == "text/html" and b"getUserMedia" in response.read()

    buffer = BytesIO()
    Image.new("RGB", (64, 64)).save(buffer, format="JPEG")
    blank = base64.b64encode(buffer.getvalue()).decode("ascii")
    frames = [{"timestamp_ms": stamp, "jpeg_base64": blank} for stamp in (0, 100)]
    assert call("/api/v1/predict", {"frames": frames}) == (200, {"status": "no_hands", "prediction": None})
    for invalid_frames in (frames[:1], frames[::-1], [frames[0], {**frames[1], "jpeg_base64": "bad!"}]):
        status, result = call("/api/v1/predict", {"frames": invalid_frames})
        assert status == 422 and isinstance(result["detail"], str)
    check_preview()
    check_hand_overlay()
    print("PASS: health, model metadata, OpenAPI, browser demo, no hands, and invalid requests")
    print("PASS: live preview validates frames, mirrors JPEGs, and draws only the hand overlay")


if __name__ == "__main__":
    main()
