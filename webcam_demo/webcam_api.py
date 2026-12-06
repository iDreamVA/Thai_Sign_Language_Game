"""Webcam preview and prediction interfaces."""

import argparse
import sys
from base64 import b64decode
from contextlib import asynccontextmanager, closing
from hashlib import file_digest
from io import BytesIO
from pathlib import Path
from time import perf_counter
from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tsl_core.camera import LandmarkTracker
from tsl_core.config import DEFAULT_MODEL_DIR
from tsl_core.inference import SignPredictor
from tsl_core.jpeg import INVALID_JPEG, MAX_JPEG_BYTES, MAX_JPEG_SIDE, decode_bgr_jpeg


APP_DIR = Path(__file__).resolve().parent


class WebcamFrame(BaseModel):
    timestamp_ms: float = Field(ge=0, strict=True, allow_inf_nan=False,
                                description="Capture time in milliseconds within this window")
    jpeg_base64: str = Field(min_length=4, max_length=400_000,
                             description="Unmirrored JPEG encoded as base64, without a data URL prefix")


class WebcamWindow(BaseModel):
    frames: list[WebcamFrame] = Field(min_length=2, max_length=60,
                                     description="Frames in strictly increasing capture-time order")


class Prediction(BaseModel):
    sign_id: str
    thai: str
    raw_sign_id: str
    raw_confidence: float = Field(ge=0, le=1)
    rejected_low_confidence: bool
    probabilities: list[float] = Field(description="Scores indexed by /api/v1/model classes")


class PredictionResult(BaseModel):
    status: Literal["predicted", "no_hands"]
    prediction: Prediction | None


class InvalidInput(BaseModel):
    detail: str


class SignClass(BaseModel):
    index: int
    sign_id: str
    thai: str


class ModelInfo(BaseModel):
    model_sha256: str
    sequence_frames: int
    input_features: int
    confidence_threshold: float
    null_index: int
    classes: list[SignClass]


async def invalid_webcam_input(_request: Request, error: RequestValidationError):
    issue = error.errors()[0]
    location = ".".join(str(part) for part in issue["loc"])
    return JSONResponse({"detail": f"{location}: {issue['msg']}"}, status_code=422)


def decode_jpeg(frame: WebcamFrame, index: int):
    try:
        return decode_bgr_jpeg(b64decode(frame.jpeg_base64, validate=True))
    except INVALID_JPEG as error:
        raise HTTPException(422, f"frames[{index}].jpeg_base64 must contain a valid JPEG "
                                 f"with each side at most {MAX_JPEG_SIDE} pixels") from error


def render_preview(tracker, data: bytes):
    frame, _ = tracker.process(decode_bgr_jpeg(data), perf_counter())
    buffer = BytesIO()
    frame.preview().save(buffer, format="JPEG", quality=80)
    return buffer.getvalue()


class WebcamAPI:
    """Own the prediction model and routes for one webcam API."""

    def __init__(self, model_dir):
        self._model_dir = model_dir
        self.app = FastAPI(title="Thai Sign Language Webcam API", version="1.0.0", lifespan=self._lifespan)
        self.app.add_exception_handler(RequestValidationError, invalid_webcam_input)
        self.app.add_api_route("/", self.webcam_demo, include_in_schema=False)
        self.app.add_api_route("/health", self.health)
        self.app.add_api_route("/api/v1/model", self.model_info, response_model=ModelInfo)
        self.app.add_api_route(
            "/api/v1/predict", self.predict, methods=["POST"], response_model=PredictionResult,
            responses={422: {"model": InvalidInput}},
        )
        self.app.add_api_websocket_route("/api/v1/preview", self.live_preview)

    @asynccontextmanager
    async def _lifespan(self, app: FastAPI):
        model_dir = Path(getattr(app.state, 'model_dir', self._model_dir))
        predictor = SignPredictor(model_dir)
        with (model_dir / "model.torchscript.pt").open("rb") as model_file:
            model_sha256 = file_digest(model_file, "sha256").hexdigest()
        self._predictor = predictor
        self._model_info = {**predictor.metadata, "model_sha256": model_sha256}
        try:
            yield
        finally:
            del self._predictor, self._model_info

    def webcam_demo(self):
        return FileResponse(APP_DIR / "webcam_client.html", media_type="text/html")

    def health(self):
        return {"status": "ready"}

    def model_info(self):
        return self._model_info

    async def live_preview(self, socket: WebSocket):
        origin = socket.headers.get("origin")
        host = socket.url.netloc
        if origin is not None and origin not in (f"http://{host}", f"https://{host}"):
            await socket.close(code=1008)
            return

        await socket.accept()
        tracker = await run_in_threadpool(LandmarkTracker)
        try:
            while True:
                message = await socket.receive()
                if message["type"] == "websocket.disconnect":
                    break
                data = message.get("bytes")
                if data is None:
                    await socket.close(code=1003)
                    break
                if len(data) > MAX_JPEG_BYTES:
                    await socket.close(code=1009)
                    break
                try:
                    annotated = await run_in_threadpool(render_preview, tracker, data)
                except INVALID_JPEG:
                    await socket.close(code=1007)
                    break
                await socket.send_bytes(annotated)
        except WebSocketDisconnect:
            pass
        finally:
            await run_in_threadpool(tracker.close)

    def predict(self, window: WebcamWindow):
        timestamps = np.array([frame.timestamp_ms for frame in window.frames])
        if (np.diff(timestamps) <= 0).any():
            raise HTTPException(422, "timestamp_ms must increase strictly across frames")

        timestamps -= timestamps[0]
        sequence = []
        with closing(LandmarkTracker()) as tracker:
            for index, frame in enumerate(window.frames):
                captured, _ = tracker.process(decode_jpeg(frame, index), timestamps[index] / 1000)
                sequence.append(captured.coordinates)
        coordinates = np.stack(sequence)
        if not np.isfinite(coordinates[:, :42]).all(axis=-1).any():
            return {"status": "no_hands", "prediction": None}

        prediction = self._predictor.predict_landmarks(coordinates, timestamps)
        return {"status": "predicted", "prediction": prediction}


def create_app(model_dir=DEFAULT_MODEL_DIR):
    return WebcamAPI(model_dir).app


app = create_app()


if __name__ == '__main__':
    import uvicorn

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8001)
    parser.add_argument('--model-dir', type=Path)
    args = parser.parse_args()
    if args.model_dir is not None:
        app.state.model_dir = args.model_dir
    uvicorn.run(app, host=args.host, port=args.port, access_log=False)
