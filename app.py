import base64
from typing import Dict
import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import (
    SignLanguageModel,
    LessonManager,
    ProgressTracker,
    LearningSession,
    QuizSession
)

app = FastAPI(
    title="TSL Learning Web Application API",
    description="ระบบเรียนรู้และทดสอบภาษามือไทยด้วย AI (LSTM + MediaPipe)",
    version="2.0.0"
)

# เปิด CORS รองรับการเชื่อมต่อจาก Frontend (ทั้งบนคอมพิวเตอร์และมือถือ)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. โหลดทรัพยากรส่วนกลางที่ใช้ร่วมกันครั้งเดียวตอนเปิดเซิร์ฟเวอร์
ai_model = SignLanguageModel("tsl51_finger_geometry_bundle")
tracker = ProgressTracker("progress.json")
lesson_manager = LessonManager()

# 2. เก็บ Session แยกตาม IP Address รองรับผู้ใช้งานหลายคนพร้อมกัน
learning_sessions: Dict[str, LearningSession] = {}
quiz_sessions: Dict[str, QuizSession] = {}


# Schema สำหรับตรวจสอบข้อมูลภาพที่ส่งมาจากหน้าเว็บ
class FramePayload(BaseModel):
    frame: str


def decode_base64_frame(base64_str: str) -> np.ndarray:
    """แปลงภาพ Base64 จากหน้าเว็บให้เป็นภาพ OpenCV (ndarray)"""
    if "," in base64_str:
        base64_str = base64_str.split(",")[1]
    img_bytes = base64.b64decode(base64_str)
    np_arr = np.frombuffer(img_bytes, np.uint8)
    frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid image frame data")
    return frame


# --- Endpoints สำหรับหน้า Index ---
@app.get("/api/categories")
async def get_categories(request: Request):
    user_ip = request.client.host
    return lesson_manager.get_categories_with_progress(user_ip, tracker)


# --- Endpoints สำหรับหน้า Learning ---
@app.post("/api/learn/start/{cat_id}")
async def start_learning(cat_id: int, request: Request):
    user_ip = request.client.host
    category = lesson_manager.get_category_by_id(cat_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    session = LearningSession(ai_model, tracker)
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
    category = lesson_manager.get_category_by_id(cat_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    session = QuizSession(ai_model, tracker)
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