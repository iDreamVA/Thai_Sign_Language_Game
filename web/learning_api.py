"""Serve the learning game and its HTTP API."""

import base64
from binascii import Error as Base64Error
from contextlib import asynccontextmanager, closing
from math import isfinite

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend import LessonManager, ProgressTracker, SignLanguageModel
from backend.curriculum import PASS_SCORE, STATIC_DIR
from backend.sessions import LessonSessions
from tsl_core.config import DEFAULT_MODEL_DIR, PROJECT_ROOT, WINDOW_SECONDS
from tsl_core.jpeg import INVALID_JPEG, MAX_JPEG_BYTES, decode_bgr_jpeg


class FrontendFiles(StaticFiles):
    """Serve the frontend, asking browsers to revalidate so an update shows without a hard refresh."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers.setdefault('Cache-Control', 'no-cache')
        return response


class FramePayload(BaseModel):
    frame: str = Field(max_length=400_050)


def decode_jpeg(data):
    if not 0 < len(data) <= MAX_JPEG_BYTES:
        raise HTTPException(400, 'ขนาดภาพไม่ถูกต้อง')
    try:
        return decode_bgr_jpeg(data)
    except INVALID_JPEG as error:
        raise HTTPException(400, 'อ่านภาพ JPEG ไม่ได้') from error


def decode_base64_frame(data: str):
    try:
        return decode_jpeg(base64.b64decode(data.split(',', 1)[-1], validate=True))
    except (Base64Error, ValueError) as error:
        raise HTTPException(400, 'อ่านภาพ Base64 ไม่ได้') from error


class LearningAPI:
    """Own the model, vocabulary and sessions for one FastAPI application."""

    def __init__(self, model_dir, progress_path):
        self._model_dir = model_dir
        self._progress_path = progress_path
        self.app = FastAPI(
            title="TSL Learning Web Application API",
            description="ระบบเรียนรู้และทดสอบภาษามือไทยด้วย AI (LSTM + MediaPipe)",
            version="2.0.0",
            lifespan=self._lifespan,
        )
        self.app.add_middleware(
            CORSMiddleware, allow_origins=["*"], allow_credentials=True,
            allow_methods=["*"], allow_headers=["*"],
        )
        self.app.add_api_route('/health', self.health)
        self.app.add_api_route('/api/words', self.get_words)
        self.app.add_api_route('/api/categories', self.get_categories)
        for path, handler in (
            ('/api/frame', self.evaluate_frame),
            ('/api/reset', self.reset_stream),
            ('/api/learn/start/{cat_id}', self.start_learning),
            ('/api/learn/evaluate', self.evaluate_learning),
            ('/api/learn/next', self.next_learning_word),
            ('/api/quiz/start/{cat_id}', self.start_quiz),
            ('/api/quiz/check', self.check_quiz),
            ('/api/quiz/next', self.next_quiz_question),
        ):
            self.app.add_api_route(path, handler, methods=['POST'])
        self.app.mount('/', FrontendFiles(directory=STATIC_DIR, html=True), name='frontend')

    @asynccontextmanager
    async def _lifespan(self, application: FastAPI):
        model_dir = getattr(application.state, 'model_dir', self._model_dir)
        with closing(SignLanguageModel(model_dir)) as model:
            lessons = LessonManager(model)
            progress = ProgressTracker(self._progress_path)
            self._model = model
            self._lessons = lessons
            self._progress = progress
            self._sessions = LessonSessions(model, progress)
            try:
                yield
            finally:
                del self._model, self._lessons, self._progress, self._sessions

    def health(self):
        return {'status': 'ready'}

    def get_words(self, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        return {
            'categories': [
                {'id': cat.key, 'title': cat.name,
                 'words': [{'word': word.word_name, 'clip': word.find_clip()} for word in cat.words]}
                for cat in self._lessons.categories
            ],
            'passScore': PASS_SCORE, 'windowSeconds': WINDOW_SECONDS,
        }

    async def evaluate_frame(self, request: Request, target: str, sid: str = Query(min_length=1, max_length=64),
                             t: float = Query(ge=0), e: int = Query(ge=0)):
        if target not in self._model.targets or not isfinite(t):
            raise HTTPException(400, 'คำเป้าหมายหรือเวลาของภาพไม่ถูกต้อง')
        jpeg = bytearray()
        async for chunk in request.stream():
            if len(jpeg) + len(chunk) > MAX_JPEG_BYTES:
                raise HTTPException(400, 'ขนาดภาพไม่ถูกต้อง')
            jpeg.extend(chunk)
        return await run_in_threadpool(self._evaluate_jpeg, jpeg, t / 1000, target, sid, e)

    def _evaluate_jpeg(self, jpeg, now, target, sid, epoch):
        return self._model.evaluate(decode_jpeg(jpeg), now, target, sid, epoch)

    def reset_stream(self, sid: str = Query(min_length=1, max_length=64)):
        self._model.reset(sid)
        return {'ok': True}

    def _category(self, category_id):
        category = self._lessons.get_category_by_id(category_id)
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found")
        return category

    async def get_categories(self, request: Request):
        return self._lessons.get_categories_with_progress(request.client.host, self._progress)

    async def start_learning(self, cat_id: int, request: Request):
        session = self._sessions.start_learning(self._category(cat_id), request.client.host)
        return {"message": "Lesson started", "currentWord": session.current_word.get_word_info()}

    def _learning_for(self, request: Request):
        session = self._sessions.learning_for(request.client.host)
        if session is None:
            raise HTTPException(status_code=400, detail="Learning session not started")
        return session

    async def evaluate_learning(self, payload: FramePayload, request: Request):
        return self._learning_for(request).evaluate_practice(decode_base64_frame(payload.frame))

    async def next_learning_word(self, request: Request):
        word = self._learning_for(request).next_word()
        if word is not None:
            return {"isCompleted": False, "currentWord": word.get_word_info()}
        return {"isCompleted": True, "message": "เรียนครบทุกคำในหมวดแล้ว"}

    async def start_quiz(self, cat_id: int, request: Request):
        session = self._sessions.start_quiz(self._category(cat_id), request.client.host)
        return {"message": "Quiz started", "currentQuestion": session.current_word.get_word_info()}

    def _quiz_for(self, request: Request):
        session = self._sessions.quiz_for(request.client.host)
        if session is None:
            raise HTTPException(status_code=400, detail="Quiz session not started")
        return session

    async def check_quiz(self, payload: FramePayload, request: Request):
        return self._quiz_for(request).check_answer(decode_base64_frame(payload.frame))

    async def next_quiz_question(self, request: Request):
        word = self._quiz_for(request).next_question()
        if word is not None:
            return {"isFinished": False, "currentQuestion": word.get_word_info()}
        return {"isFinished": True, "message": "Congratulation! ทำแบบทดสอบครบทุกคำแล้ว"}


def create_app(model_dir=DEFAULT_MODEL_DIR, progress_path=PROJECT_ROOT / 'data' / 'progress.json'):
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    return LearningAPI(model_dir, progress_path).app


app = create_app()
