# ไฟล์ประกอบและ API ของหน้าเว็บ

เอกสารนี้สำหรับคนที่จะใส่คลิป หรือเอา API จริงมาต่อกับหน้าเว็บ (`web/static/`) โดยไม่ต้องอ่านโค้ดทั้งหมด

## 1. ไฟล์ที่ต้องวาง

| อะไร | วางไว้ที่ | ชื่อไฟล์ | ถ้ายังไม่มีไฟล์ |
| --- | --- | --- | --- |
| คลิปท่าของแต่ละคำ (ช่อง "ดูท่า" ในหน้าเรียน) | `web/static/clips/` | ชื่อคำภาษาไทยตรงตามรายการคำ เช่น `สวัสดี.mp4` รองรับ `.mp4` `.webm` `.mov` | ช่องขึ้นว่า "ยังไม่มีคลิปของคำนี้" พร้อมบอกที่วางไฟล์ ปุ่ม "ดูอีกรอบ" กดไม่ได้ |
| คลิปสอนใช้เว็บ (กล่องวิดีโอในหน้าแรก) | `web/static/clips/` | `demo.mp4` (แก้ชื่อได้ที่ `DEMO_CLIP` ใน `static/js/pages/home.js`) | กล่องขึ้นว่า "ยังไม่มีคลิปสอนใช้งาน" พร้อมบอกที่วางไฟล์ |
| ฟอนต์ Mitr | `web/static/fonts/` | มีครบแล้ว 5 น้ำหนัก (Light ถึง Bold) | - |

ไม่มีรูปภาพอื่น โลโก้และไอคอนเป็น SVG ที่เขียนไว้ในโค้ดแล้ว

ข้อควรรู้
- ชื่อคลิปคำต้องตรงกับคำใน `/api/categories` ทุกตัวอักษร (ดูรายการคำได้ที่ http://127.0.0.1:8000/api/categories) คลิป `ฉัน.mp4` ใช้ท่าวางมือที่อก (`ฉัน_var_1`)
- Backend หาคลิปใหม่ทุกครั้งที่เปิดหน้าเว็บ ถ้ารันด้วย Docker ที่เชื่อมโฟลเดอร์ `clips` แบบ bind mount สามารถวางคลิปเพิ่มแล้วรีเฟรชหน้าเว็บได้ทันที
- คลิปคำเล่นแบบปิดเสียง เล่นอัตโนมัติครั้งเดียวเมื่อเปิดหน้า (มีปุ่ม "วนซ้ำ" และกด Space เพื่อดูอีกรอบ) ส่วนคลิปหน้าแรกเล่นเมื่อกดปุ่ม และมีเสียงได้
- โหมด mock (`mock.html`) ใช้รายการคำที่ฝังไว้ใน `static/mock.js` ซึ่งตั้ง `clip` เป็น `null` ทุกคำ จึงไม่เห็นคลิปคำใน mock ถ้าจะลองคลิปคำให้เปิดเว็บจริง (`index.html`) คลิปหน้าแรกเห็นได้ทั้งสองแบบ

## 2. API ที่หน้าเว็บเรียก

หน้าเว็บเรียก API ผ่าน `static/js/api.js` โดยฝั่งเซิร์ฟเวอร์อยู่ใน `web/learning_api.py` (เชื่อมกับคลาส OOP ใน `backend/`) และเสิร์ฟหน้าเว็บที่ URL เดียวกัน

### `GET /api/categories` รายการหมวด คำศัพท์ และความคืบหน้า

เรียกครั้งเดียวตอนเปิดเว็บ (`getCategoriesData()` ใน `static/js/api.js` ถูกเรียกจาก `static/js/main.js`)

ตอบกลับ
```json
[
  {
    "categoryId": 1,
    "name": "ทักทายและมารยาท",
    "words": [
      { "wordId": 1, "wordName": "สวัสดี", "videoPath": "/static/clips/สวัสดี.mp4", "targetPercent": 50.0 },
      { "wordId": 2, "wordName": "สบายดี", "videoPath": null, "targetPercent": 50.0 }
    ],
    "progress": {
      "learnedCount": 1,
      "quizzedCount": 0,
      "totalWords": 4,
      "isCompleted": false,
      "learnedWordIds": [1],
      "quizzedWordIds": []
    }
  }
]
```
- `categoryId` ใช้เป็นรหัสหมวดในเซสชันและ URL ของหน้า เช่น `#/learn/1/0`
- `videoPath` เป็น path ของคลิปที่เมธอด `SignWord.find_clip()` ค้นหาอัตโนมัติจากชื่อคำใน `web/static/clips/` (เช่น "/static/clips/สวัสดี.mp4") หรือ `null` หากยังไม่มีไฟล์คลิปของคำนั้น
- `targetPercent` คะแนนร้อยละที่ถือว่าผ่าน (ค่าเริ่มต้น `50.0`)
- `progress` โหลดมาจาก `ProgressTracker` (`data/progress.json`) แยกตาม IP ของผู้ใช้
- แบบทดสอบแสดงคำทีละข้อ **ตามลำดับคำในหมวด**

### API ของโหมดเรียนรู้ (`LearningSession`)

1. **`POST /api/learn/start/{cat_id}`** — เปิดเซสชันเรียนรู้ของหมวด `cat_id` สำหรับ IP ปัจจุบัน (เรียกผ่าน `startLearningSession()` ใน `static/js/api.js`)
2. **`POST /api/learn/evaluate`** — ส่งภาพจากกล้องไปประเมินคำปัจจุบัน (เรียกผ่าน `evaluateLearningFrame()`)
3. **`POST /api/learn/next`** — เลื่อนลำดับคำในเซสชันไปคำถัดไป (เรียกผ่าน `nextLearningWord()`)

คำขอของ `POST /api/learn/evaluate`
- body (`Content-Type: application/json`):
```json
{
  "frame": "data:image/jpeg;base64,..."
}
```
*(ภาพ JPEG ที่หน้าเว็บย่อด้านที่ยาวที่สุดไม่เกิน 512 พิกเซล ไม่กลับซ้ายขวา)*

ตอบกลับของ `POST /api/learn/evaluate`
```json
{
  "wordId": 1,
  "wordName": "สวัสดี",
  "state": "predicted",
  "progress": 1.0,
  "confidence": 81.2,
  "isPass": true,
  "hands": [ [[0.52, 0.41], [0.55, 0.38], "... 21 จุด"] ],
  "handSides": [0]
}
```
- `hands` จุดของมือแต่ละข้างที่เห็น ข้างละ 21 จุด `[x, y]` เป็นสัดส่วน 0 ถึง 1 ของภาพ ใช้วาดเส้นมือบนกล้อง ไม่เห็นมือให้ส่ง `[]`
- `handSides` ระบุข้างของมือแต่ละรายการใน `hands` (`0` ซ้าย `1` ขวาของผู้ทำท่า) เพื่อให้เส้นมือไม่สลับกันเมื่อเห็นเพียงข้างเดียว
- `state` มี 3 ค่า: `nohand` ไม่เห็นมือ, `collecting` เห็นมือแล้วแต่ยังเก็บท่าไม่ครบ, `predicted` มีผลทำนายแล้ว
- `progress` 0 ถึง 1 เก็บท่าไปแล้วกี่ส่วนของช่วงเวลา 2 วินาที
- `confidence` ความมั่นใจร้อยละ (0–100) ของคำเป้าหมาย และ `isPass` เป็น `true` เมื่อถึงเกณฑ์ (พร้อมบันทึกลง `progress.json` อัตโนมัติ)

### API ของโหมดแบบทดสอบ (`QuizSession`)

1. **`POST /api/quiz/start/{cat_id}`** — เปิดเซสชันแบบทดสอบของหมวด `cat_id` สำหรับ IP ปัจจุบัน (เรียกผ่าน `startQuizSession()`)
2. **`POST /api/quiz/check`** — ส่งภาพจากกล้องไปตรวจคำตอบข้อปัจจุบัน (เรียกผ่าน `checkQuizFrame()`)
3. **`POST /api/quiz/next`** — เลื่อนไปโจทย์ข้อถัดไปในหมวด (เรียกผ่าน `nextQuizQuestion()`)

คำขอของ `POST /api/quiz/check` ใช้รูปแบบ JSON Base64 เหมือน `/api/learn/evaluate`

ตอบกลับของ `POST /api/quiz/check`
```json
{
  "wordId": 1,
  "wordName": "สวัสดี",
  "state": "predicted",
  "progress": 1.0,
  "status": "PASSED",
  "confidence": 81.2,
  "hands": [ [[0.52, 0.41], "... 21 จุด"] ],
  "handSides": [0]
}
```
- `status` มี 4 ค่า: `NOHAND`, `COLLECTING`, `LOW_CONFIDENCE` และ `PASSED` (เมื่อ `PASSED` เซิร์ฟเวอร์จะบันทึก `wordId` ลงรายการที่สอบผ่านใน `progress.json` อัตโนมัติ)
- หากคำขอผิดพลาด backend ตอบ HTTP 4xx พร้อม `detail` ถ้ารับผลไม่ได้ติดกัน 3 ครั้ง หน้าเว็บจะแจ้งเตือน

วิธีที่หน้าเว็บแปลผลอยู่ที่ฟังก์ชัน `readResult` ใน `static/js/camera.js` (ผ่านเมื่อคะแนนถึง `passScore`, "ใกล้แล้ว" เมื่อได้ 60% ของเกณฑ์ขึ้นไป)

## 3. โหมด mock ปลอมอะไรบ้าง

`static/mock.js` (โหลดเฉพาะใน `mock.html`) แทนที่ `fetch` ของ `/api/categories`, `/api/learn/*` และ `/api/quiz/*` และแทนกล้องด้วยภาพจำลอง
- `/api/categories` ตอบรายการคำที่ฝังไว้ในไฟล์ (คลิปเป็น `null` ทุกคำ)
- `/api/learn/evaluate` และ `/api/quiz/check` สร้างผลตามโหมดที่เลือกในแผง "ทดสอบ" (ไม่มีมือ / ทำท่าถูก / ใกล้แล้ว / ทำท่าผิด) ในรูปแบบเดียวกับข้างบน
- ความคืบหน้าเก็บแยกจากเว็บจริง (key ขึ้นต้นด้วย `mock:` ใน localStorage)

ถ้าแก้รูปแบบ API ให้แก้ตัวจำลองใน `mock.js` ตามด้วย ไม่งั้นโหมด mock จะไม่ตรงกับของจริง