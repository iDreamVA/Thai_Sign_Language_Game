import base64
from binascii import Error as Base64Error
from contextlib import asynccontextmanager
from io import BytesIO
from math import isfinite
from pathlib import Path
from typing import Dict

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from backend import (
    SignLanguageModel,
    LessonManager,
    ProgressTracker,
    LearningSession,
    QuizSession
)
from backend.ai_model import MODEL_DIR, WINDOW_SECONDS
from backend.curriculum import PASS_SCORE, STATIC_DIR


MAX_FRAME_BYTES = 300_000


@asynccontextmanager
async def lifespan(application):
    model = SignLanguageModel(getattr(application.state, 'model_dir', MODEL_DIR))
    application.state.model = model
    application.state.lessons = LessonManager(model)
    application.state.tracker = ProgressTracker(Path(__file__).with_name('progress.json'))
    try:
        yield
    finally:
        model.close()
        learning_sessions.clear()
        quiz_sessions.clear()


app = FastAPI(
    title="TSL Learning Web Application API",
    description="ระบบเรียนรู้และทดสอบภาษามือไทยด้วย AI (LSTM + MediaPipe)",
    version="2.0.0",
    lifespan=lifespan,
)

# เปิด CORS รองรับการเชื่อมต่อจาก Frontend (ทั้งบนคอมพิวเตอร์และมือถือ)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

learning_sessions: Dict[str, LearningSession] = {}
quiz_sessions: Dict[str, QuizSession] = {}


# Schema สำหรับตรวจสอบข้อมูลภาพที่ส่งมาจากหน้าเว็บ
class FramePayload(BaseModel):
    frame: str = Field(max_length=400_050)


def decode_jpeg(data):
    if not 0 < len(data) <= MAX_FRAME_BYTES:
        raise HTTPException(400, 'ขนาดภาพไม่ถูกต้อง')
    try:
        with Image.open(BytesIO(data), formats=('JPEG',)) as image:
            if max(image.size) > 1280:
                raise ValueError('ภาพใหญ่เกินไป')
            return cv2.cvtColor(np.asarray(image.convert('RGB')), cv2.COLOR_RGB2BGR)
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise HTTPException(400, 'อ่านภาพ JPEG ไม่ได้') from error


def decode_base64_frame(base64_str: str) -> np.ndarray:
    try:
        return decode_jpeg(base64.b64decode(base64_str.split(',', 1)[-1], validate=True))
    except (Base64Error, ValueError) as error:
        raise HTTPException(400, 'อ่านภาพ Base64 ไม่ได้') from error


@app.get('/health')
def health():
    return {'status': 'ready'}


@app.get('/api/words')
def get_words(request: Request, response: Response):
    response.headers['Cache-Control'] = 'no-store'
    return {
        'categories': [
            {'id': cat.key, 'title': cat.name,
             'words': [{'word': word.word_name, 'clip': word.find_clip()} for word in cat.words]}
            for cat in request.app.state.lessons.categories
        ],
        'passScore': PASS_SCORE, 'windowSeconds': WINDOW_SECONDS,
    }


@app.post('/api/frame')
async def evaluate_frame(request: Request, target: str, sid: str = Query(min_length=1, max_length=64),
                         t: float = Query(ge=0), e: int = Query(ge=0)):
    model = request.app.state.model
    if target not in model.targets or not isfinite(t):
        raise HTTPException(400, 'คำเป้าหมายหรือเวลาของภาพไม่ถูกต้อง')
    jpeg = bytearray()
    async for chunk in request.stream():
        if len(jpeg) + len(chunk) > MAX_FRAME_BYTES:
            raise HTTPException(400, 'ขนาดภาพไม่ถูกต้อง')
        jpeg.extend(chunk)

    def process():
        return model.evaluate(decode_jpeg(jpeg), t / 1000, target, sid, e)

    return await run_in_threadpool(process)


@app.post('/api/reset')
def reset_stream(request: Request, sid: str = Query(min_length=1, max_length=64)):
    request.app.state.model.reset(sid)
    return {'ok': True}


# --- Endpoints สำหรับหน้า Index ---
@app.get("/api/categories")
async def get_categories(request: Request):
    user_ip = request.client.host
    return request.app.state.lessons.get_categories_with_progress(user_ip, request.app.state.tracker)


# --- Endpoints สำหรับหน้า Learning ---
@app.post("/api/learn/start/{cat_id}")
async def start_learning(cat_id: int, request: Request):
    user_ip = request.client.host
    category = request.app.state.lessons.get_category_by_id(cat_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    if previous := learning_sessions.get(user_ip):
        request.app.state.model.reset(previous)
    session = LearningSession(request.app.state.model, request.app.state.tracker)
    session.start_lesson(category, user_ip)
    learning_sessions[user_ip] = session

    first_word = category.get_word_by_index(0)
    return {"message": "Lesson started", "currentWord": first_word.get_word_info()}


@app.post("/api/learn/evaluate")
async def evaluate_learning(payload: FramePayload, request: Request):
    user_ip = request.client.host
    session = learning_sessions.get(user_ip)
    if not session:
        raise HTTPException(status_code=400, detail="Learning session not started")

    frame = decode_base64_frame(payload.frame)
    return session.evaluate_practice(frame)


@app.post("/api/learn/next")
async def next_learning_word(request: Request):
    user_ip = request.client.host
    session = learning_sessions.get(user_ip)
    if not session:
        raise HTTPException(status_code=400, detail="Learning session not started")

    next_w = session.next_word()
    if next_w:
        return {"isCompleted": False, "currentWord": next_w.get_word_info()}
    return {"isCompleted": True, "message": "เรียนครบทุกคำในหมวดแล้ว"}


# --- Endpoints สำหรับหน้า Quiz ---
@app.post("/api/quiz/start/{cat_id}")
async def start_quiz(cat_id: int, request: Request):
    user_ip = request.client.host
    category = request.app.state.lessons.get_category_by_id(cat_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    if previous := quiz_sessions.get(user_ip):
        request.app.state.model.reset(previous)
    session = QuizSession(request.app.state.model, request.app.state.tracker)
    session.start_quiz(category, user_ip)
    quiz_sessions[user_ip] = session

    first_word = category.get_word_by_index(0)
    return {"message": "Quiz started", "currentQuestion": first_word.get_word_info()}


@app.post("/api/quiz/check")
async def check_quiz(payload: FramePayload, request: Request):
    user_ip = request.client.host
    session = quiz_sessions.get(user_ip)
    if not session:
        raise HTTPException(status_code=400, detail="Quiz session not started")

    frame = decode_base64_frame(payload.frame)
    return session.check_answer(frame)


@app.post("/api/quiz/next")
async def next_quiz_question(request: Request):
    user_ip = request.client.host
    session = quiz_sessions.get(user_ip)
    if not session:
        raise HTTPException(status_code=400, detail="Quiz session not started")

    next_q = session.next_question()
    if next_q:
        return {"isFinished": False, "currentQuestion": next_q.get_word_info()}
    return {"isFinished": True, "message": "Congratulation! ทำแบบทดสอบครบทุกคำแล้ว"}


app.mount('/', StaticFiles(directory=STATIC_DIR, html=True), name='frontend')
