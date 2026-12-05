"""เว็บฝึกภาษามือไทย: เสิร์ฟหน้าเว็บและทำนายท่าจากภาพกล้องที่เบราว์เซอร์ส่งมา

รัน:  .\\webcam_demo\\.venv\\Scripts\\python.exe .\\web\\server.py
แล้วเปิด http://127.0.0.1:8000

ใช้ไลบรารีมาตรฐานของ Python อย่างเดียว (ไม่ต้องติดตั้งอะไรเพิ่มจาก webcam_demo/requirements.txt)
เบราว์เซอร์เปิดกล้อง ส่งภาพ JPEG มาทีละเฟรม เซิร์ฟเวอร์ใช้ MediaPipe Holistic และโมเดล LSTM
ตัวเดียวกับ webcam_demo แล้วตอบกลับเป็น JSON
"""

import argparse
import json
import mimetypes
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import cv2
import mediapipe as mp
import numpy as np
import torch

ROOT = Path(__file__).resolve().parent
DEMO_DIR = ROOT.parent / 'webcam_demo'
sys.path.insert(0, str(DEMO_DIR))

from camera import extract_coordinates  # noqa: E402
from sign_catalog import CATEGORIES, SignCatalog  # noqa: E402
from tsl_inference import SignPredictor  # noqa: E402

STATIC_DIR = ROOT / 'static'
CLIP_DIR = STATIC_DIR / 'clips'
CLIP_TYPES = ('.mp4', '.webm', '.mov')

# ชื่อหมวดภาษาไทยบนหน้าเว็บ (key ตรงกับ sign_catalog.CATEGORIES ซึ่งเก็บชื่อภาษาอังกฤษ)
# ลำดับหมวดและลำดับคำใช้ตาม sign_catalog.CATEGORIES (10 หมวด 50 คำ 51 ท่า)
WEB_TITLES = {
    'greetings': 'ทักทายและมารยาท',
    'questions': 'คำถามในบทสนทนา',
    'family': 'แนะนำตัวและครอบครัว',
    'daily': 'กิจกรรมในชีวิตประจำวัน',
    'feelings': 'ความรู้สึกและอาการทางกาย',
    'places': 'สถานที่รอบตัว',
    'time': 'วันและเวลา',
    'life': 'ชีวิตและความสัมพันธ์',
    'food': 'อาหารในชีวิตประจำวัน',
    'communication': 'ภาษามือและการสื่อสาร',
}
# ลำดับคำเฉพาะหมวด ถ้าอยากให้ต่างจาก sign_catalog (ว่างไว้ = ใช้ลำดับของ sign_catalog)
WEB_ORDER = {}

PASS_SCORE = 0.5         # คะแนนที่ถือว่าผ่าน (ท่าแต่ละคำ และแบบทดสอบทั้งหมวด)
WINDOW_SECONDS = 2.0      # ช่วงท่าที่ใช้ทำนาย เท่ากับค่าเริ่มต้นของ webcam_demo
PREDICT_EVERY = 0.3       # ทำนายซ้ำทุก 0.3 วินาที
GAP_RESET = 0.6           # ไม่เห็นมือ/ไม่มีเฟรมนานเกินนี้ ให้เริ่มเก็บท่าใหม่
SESSION_TIMEOUT = 120     # ปิด session ที่ไม่ได้ใช้นานเกินนี้ (วินาที)


def find_clip(word):
    for suffix in CLIP_TYPES:
        if (CLIP_DIR / f'{word}{suffix}').is_file():
            return f'clips/{word}{suffix}'
    return None


class Recognizer:
    """เก็บเฟรมของผู้ใช้หนึ่งคน แล้วทำนายจากช่วงท่า 2 วินาทีล่าสุด"""

    def __init__(self, predictor):
        self.predictor = predictor
        self.lock = threading.Lock()
        self.holistic = mp.solutions.holistic.Holistic(
            model_complexity=1, smooth_landmarks=True,
            min_detection_confidence=0.5, min_tracking_confidence=0.5,
        )
        self.samples = deque()
        self.last_frame = None
        self.last_hand = None
        self.last_predict = 0.0
        self.last_result = None
        self.epoch = None          # เปลี่ยนทุกครั้งที่หน้าเว็บเปลี่ยนคำเป้าหมาย
        self.used_at = time.monotonic()

    def close(self):
        self.holistic.close()

    def reset(self):
        self.samples.clear()
        self.last_hand = None
        self.last_result = None

    def process(self, jpeg, now, target, epoch=None):
        self.used_at = time.monotonic()
        # เปลี่ยนคำแล้ว ล้างท่าเก่าทิ้งก่อน กันไม่ให้ท่าของคำก่อนหน้าถูกนับเป็นคำใหม่
        if epoch != self.epoch:
            self.reset()
            self.epoch = epoch
        image = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError('อ่านภาพไม่ได้')
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        landmarks = self.holistic.process(rgb)

        hands = []
        for hand in (landmarks.left_hand_landmarks, landmarks.right_hand_landmarks):
            if hand is not None:
                hands.append([[round(p.x, 4), round(p.y, 4)] for p in hand.landmark])

        if self.last_frame is not None and (now - self.last_frame > GAP_RESET or now < self.last_frame):
            self.reset()
        self.last_frame = now
        if hands:
            self.last_hand = now
        if self.last_hand is None or now - self.last_hand > GAP_RESET:
            self.reset()
            return {'hands': hands, 'state': 'nohand', 'progress': 0, 'result': None}

        self.samples.append((now, extract_coordinates(landmarks)))
        while len(self.samples) > 2 and self.samples[1][0] < now - WINDOW_SECONDS:
            self.samples.popleft()
        elapsed = now - self.samples[0][0]
        state = 'collecting'
        if elapsed >= WINDOW_SECONDS and now - self.last_predict >= PREDICT_EVERY:
            self.last_result = self.predict(target)
            self.last_predict = now
        if self.last_result is not None:
            state = 'predicted'
        return {'hands': hands, 'state': state,
                'progress': round(min(elapsed / WINDOW_SECONDS, 1), 3), 'result': self.last_result}

    def predict(self, target):
        stamps = np.array([s[0] for s in self.samples])
        coordinates = np.stack([s[1] for s in self.samples])
        prediction = self.predictor.predict_landmarks(coordinates, (stamps - stamps[0]) * 1000)
        probabilities = prediction['probabilities']
        classes = self.predictor.metadata['classes']
        null_index = self.predictor.metadata['null_index']
        # คำเดียวกันอาจมีหลายรูปท่า (เช่น ฉัน) รวมความน่าจะเป็นทุกรูปท่าของคำนั้น
        by_word = {}
        for item, p in zip(classes, probabilities):
            if item['index'] != null_index:
                by_word[item['thai']] = by_word.get(item['thai'], 0.0) + p
        top_word = max(by_word, key=by_word.get)
        return {
            'top': top_word,
            'topScore': round(by_word[top_word], 4),
            'target': target,
            'score': round(by_word.get(target, 0.0), 4) if target else None,
            'none': round(probabilities[null_index], 4),
        }


class App:
    def __init__(self, model_dir):
        torch.set_num_threads(max(1, min(torch.get_num_threads(), 4)))
        self.predictor = SignPredictor(model_dir)
        self.predictor.validate_webcam_model()
        self.catalog = SignCatalog(self.predictor.metadata)
        self.sessions = {}
        self.sessions_lock = threading.Lock()
        self.words = self.build_words()

    def build_words(self):
        groups = self.catalog.grouped_classes()
        categories = []
        for key, (title, _) in CATEGORIES.items():
            words = list(dict.fromkeys(item['thai'] for item in groups[key]))
            order = WEB_ORDER.get(key, '').split()
            words.sort(key=lambda w: order.index(w) if w in order else len(order))
            if words:
                categories.append({
                    'id': key,
                    'title': WEB_TITLES.get(key, title),
                    'words': [{'word': w, 'clip': find_clip(w)} for w in words],
                })
        return {'categories': categories, 'passScore': PASS_SCORE, 'windowSeconds': WINDOW_SECONDS}

    def session(self, sid):
        with self.sessions_lock:
            now = time.monotonic()
            for old in [k for k, s in self.sessions.items() if now - s.used_at > SESSION_TIMEOUT]:
                self.sessions.pop(old).close()
            if sid not in self.sessions:
                self.sessions[sid] = Recognizer(self.predictor)
            return self.sessions[sid]


class Handler(BaseHTTPRequestHandler):
    app: App = None
    server_version = 'TSLWeb/1.0'

    def log_message(self, fmt, *args):
        if not self.path.startswith('/api/frame'):
            super().log_message(fmt, *args)

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path == '/api/words':
            # อ่านรายการคลิปใหม่ทุกครั้ง เพื่อให้วางไฟล์คลิปเพิ่มได้โดยไม่ต้องรีสตาร์ต
            self.app.words = self.app.build_words()
            return self.send_json(self.app.words)
        if path == '/':
            path = '/index.html'
        file = (STATIC_DIR / path.lstrip('/')).resolve()
        if STATIC_DIR not in file.parents or not file.is_file():
            return self.send_error(404)
        data = file.read_bytes()
        kind = mimetypes.guess_type(file.name)[0] or 'application/octet-stream'
        if kind.startswith('text/') or kind == 'application/javascript':
            kind += '; charset=utf-8'
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == '/api/frame':
            sid = query.get('sid', [''])[0][:64]
            if not sid:
                return self.send_json({'error': 'ไม่มี sid'}, 400)
            try:
                now = float(query.get('t', ['0'])[0]) / 1000
            except ValueError:
                return self.send_json({'error': 't ไม่ถูกต้อง'}, 400)
            target = query.get('target', [''])[0] or None
            epoch = query.get('e', [''])[0][:32] or None
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 4_000_000:
                return self.send_json({'error': 'ขนาดภาพไม่ถูกต้อง'}, 400)
            jpeg = self.rfile.read(length)
            recognizer = self.app.session(sid)
            try:
                with recognizer.lock:
                    return self.send_json(recognizer.process(jpeg, now, target, epoch))
            except ValueError as exc:
                return self.send_json({'error': str(exc)}, 400)
        if url.path == '/api/reset':
            sid = query.get('sid', [''])[0][:64]
            if not sid:
                return self.send_json({'error': 'ไม่มี sid'}, 400)
            recognizer = self.app.session(sid)
            with recognizer.lock:
                recognizer.reset()
            return self.send_json({'ok': True})
        self.send_error(404)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--model-dir', type=Path, default=DEMO_DIR / 'model')
    args = parser.parse_args()
    mimetypes.add_type('application/javascript', '.js')
    mimetypes.add_type('font/ttf', '.ttf')
    Handler.app = App(args.model_dir)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f'เปิดเว็บที่ http://127.0.0.1:{args.port}  (กด Ctrl+C เพื่อปิด)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
