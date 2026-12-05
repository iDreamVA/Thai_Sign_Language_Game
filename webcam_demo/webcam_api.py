"""Webcam preview and prediction interfaces."""

from base64 import b64decode
from contextlib import asynccontextmanager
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
from PIL import Image
from pydantic import BaseModel, Field

from camera import CapturedFrame, create_holistic, extract_coordinates
from tsl_inference import SignPredictor


APP_DIR = Path(__file__).resolve().parent
MAX_IMAGE_SIDE = 1280
MAX_JPEG_BYTES = 300_000
INVALID_JPEG = (ValueError, OSError, Image.DecompressionBombError)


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


@asynccontextmanager
async def lifespan(app: FastAPI):
    model_dir = APP_DIR / "model"
    predictor = SignPredictor(model_dir)
    predictor.validate_webcam_model()
    with (model_dir / "model.torchscript.pt").open("rb") as model_file:
        model_sha256 = file_digest(model_file, "sha256").hexdigest()
    app.state.predictor = predictor
    app.state.model_info = {**predictor.metadata, "model_sha256": model_sha256}
    yield


app = FastAPI(title="Thai Sign Language Webcam API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid_webcam_input(_request: Request, error: RequestValidationError):
    issue = error.errors()[0]
    location = ".".join(str(part) for part in issue["loc"])
    return JSONResponse({"detail": f"{location}: {issue['msg']}"}, status_code=422)


@app.get("/", include_in_schema=False)
def webcam_demo():
    return FileResponse(APP_DIR / "webcam_client.html", media_type="text/html")


@app.get("/health")
def health():
    return {"status": "ready"}


@app.get("/api/v1/model", response_model=ModelInfo)
def model_info(request: Request):
    return request.app.state.model_info


def decode_rgb_jpeg(data: bytes):
    with Image.open(BytesIO(data), formats=("JPEG",)) as image:
        if max(image.size) > MAX_IMAGE_SIDE:
            raise ValueError(f"JPEG sides must be at most {MAX_IMAGE_SIDE} pixels")
        return np.asarray(image.convert("RGB"))


def decode_jpeg(frame: WebcamFrame, index: int):
    try:
        return decode_rgb_jpeg(b64decode(frame.jpeg_base64, validate=True))
    except INVALID_JPEG as error:
        raise HTTPException(422, f"frames[{index}].jpeg_base64 must contain a valid JPEG "
                                 f"with each side at most {MAX_IMAGE_SIDE} pixels") from error


def render_preview(holistic, data: bytes):
    rgb = decode_rgb_jpeg(data)
    frame = CapturedFrame(rgb[:, :, ::-1], perf_counter(), holistic.process(rgb))
    buffer = BytesIO()
    frame.preview().save(buffer, format="JPEG", quality=80)
    return buffer.getvalue()


@app.websocket("/api/v1/preview")
async def live_preview(socket: WebSocket):
    origin = socket.headers.get("origin")
    host = socket.url.netloc
    if origin is not None and origin not in (f"http://{host}", f"https://{host}"):
        await socket.close(code=1008)
        return

    await socket.accept()
    holistic = await run_in_threadpool(create_holistic)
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
                annotated = await run_in_threadpool(render_preview, holistic, data)
            except INVALID_JPEG:
                await socket.close(code=1007)
                break
            await socket.send_bytes(annotated)
    except WebSocketDisconnect:
        pass
    finally:
        await run_in_threadpool(holistic.close)


@app.post("/api/v1/predict", response_model=PredictionResult, responses={422: {"model": InvalidInput}})
def predict(window: WebcamWindow, request: Request):
    timestamps = np.array([frame.timestamp_ms for frame in window.frames])
    if (np.diff(timestamps) <= 0).any():
        raise HTTPException(422, "timestamp_ms must increase strictly across frames")

    # MediaPipe tracks landmarks across frames within this request.
    with create_holistic() as holistic:
        coordinates = np.stack([
            extract_coordinates(holistic.process(decode_jpeg(frame, index)))
            for index, frame in enumerate(window.frames)
        ])
    if not np.isfinite(coordinates[:, :42]).all(axis=-1).any():
        return {"status": "no_hands", "prediction": None}

    prediction = request.app.state.predictor.predict_landmarks(coordinates, timestamps - timestamps[0])
    return {"status": "predicted", "prediction": prediction}
