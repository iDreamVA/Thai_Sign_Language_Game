# เว็บฝึกภาษามือไทย

หน้าเว็บตามดีไซน์ Figma ใช้ระบบจับจุดมือจาก `tsl_core/` และโมเดล TorchScript ใน `bundle/tsl51_finger_geometry_bundle`

- หน้าเว็บ: HTML + CSS + JavaScript ธรรมดา ไม่ต้อง build อยู่ใน `web/static/`
- `web/learning_api.py` เสิร์ฟหน้าเว็บและเปิด REST API เชื่อมกับ OOP Backend (`backend/`) สำหรับจัดการสตรีม บทเรียน แบบทดสอบ และความคืบหน้า

## วิธีรัน

เปิด Docker Desktop ในโหมด Linux containers แล้วรันจากโฟลเดอร์หลัก

```powershell
mkdir -Force .\data
docker build --platform linux/amd64 -t thai-sign-web .
docker run --rm --name thai-sign-web -p 127.0.0.1:8000:8000 --mount "type=bind,source=$((Get-Location).Path)\web\static\clips,target=/app/web/static/clips,readonly" --mount "type=bind,source=$((Get-Location).Path)\data,target=/app/data" thai-sign-web
```

ถ้ารันด้วย Python ให้สร้าง `.venv` ตาม README หลัก แล้วติดตั้งไลบรารี backend จาก `requirements.txt` ที่โฟลเดอร์หลัก

```powershell
uv pip install --python .\webcam_demo\.venv\Scripts\python.exe -r .\requirements.txt
.\web\run.ps1
```

เปิด http://127.0.0.1:8000 ในเบราว์เซอร์ (Chrome หรือ Edge) แล้วกด "อนุญาต" ตอนเบราว์เซอร์ขอใช้กล้อง

ใช้ `.\web\run.ps1 --model-dir <โฟลเดอร์โมเดล>` เพื่อเลือกโมเดลอื่น

## โหมดทดสอบ (mock)

เปิด http://127.0.0.1:8000/mock.html เพื่อลองทุกหน้าโดยไม่ใช้กล้องจริงและโมเดลจริง กดปุ่ม "ทดสอบ" มุมขวาบนเพื่อเปิดแผงเลือกผลของกล้อง
(ไม่มีมือ / ทำท่าถูก / ใกล้แล้ว / ทำท่าผิด) และทางลัด เช่น ผ่านทุกคำในหมวด สอบผ่านทุกหมวด ล้างความคืบหน้า
ความคืบหน้าในโหมดนี้แยกจากเวอร์ชันจริง เวอร์ชันจริงยังเป็น index.html เหมือนเดิม

## ทำงานยังไง

1. เบราว์เซอร์เปิดภาพสดจากกล้อง แล้วส่งเฟรมล่าสุดเป็น JPEG (ด้านยาวไม่เกิน 512 พิกเซล) ในรูปแบบ JSON Base64 ไปที่ `POST /api/learn/evaluate` (หน้าเรียน) หรือ `POST /api/quiz/check` (หน้าแบบทดสอบ) เมื่อคำขอก่อนหน้าจบ
2. เซิร์ฟเวอร์ส่งภาพเข้าเซสชันของแต่ละ IP (`LearningSession` หรือ `QuizSession`) และใช้ MediaPipe จาก `tsl_core/camera.py` หาจุดมือ แขน และหน้า ใช้ข้อมือและการเคลื่อนที่ข้ามเฟรมช่วยแยกซ้าย–ขวา และเว้นช่วงค้นหามือสำรองเมื่อค้นหาไม่เจอ
3. เก็บท่าย้อนหลัง 2 วินาที แล้วให้ LSTM ทำนายทุก 0.3 วินาที (เหมือน `LiveRecognitionSession`)
4. แถบด้านล่างแสดงความมั่นใจล่าสุดของโมเดลสำหรับคำเป้าหมาย เกณฑ์ผ่านคือ 50% (`PASS_SCORE` ใน `backend/curriculum.py`) แบบทดสอบทั้งหมวดต้องได้คะแนนรวม 50% ขึ้นไป

ทั้งสองหน้าใช้รายการ 10 หมวด 50 คำจาก `tsl_core/sign_catalog.py` และเลือกหนึ่งรูปท่าต่อคำจากค่า F1 ใน `tsl51_user_per_class.csv` ใน bundle คำว่า «ฉัน» ใช้ท่าวางมือที่อก (`ฉัน_var_1`) ให้ใช้รูปท่านี้ในคลิปตัวอย่างด้วย

แบบทดสอบจะขึ้นโจทย์ทีละข้อ **ตามลำดับคำในหมวด** (ไม่มีคลิปให้ดู)

ความคืบหน้ารายคำบันทึกฝั่งเซิร์ฟเวอร์ผ่าน `ProgressTracker` ลงไฟล์ `data/progress.json` แยกตาม IP ของผู้ใช้ (โหลดผ่าน `GET /api/categories`) ส่วนผลคะแนนรวมของแต่ละรอบสอบเก็บใน `localStorage` ของเบราว์เซอร์

## คลิปตัวอย่างท่า

วางไฟล์คลิปชื่อตรงตามคำไว้ที่ `web/static/clips/` เช่น `web/static/clips/สวัสดี.mp4`
(รองรับ .mp4 .webm .mov และต้องไม่มีช่องว่างเกินในชื่อไฟล์) แล้วรีเฟรชหน้าเว็บ
คำสั่ง Docker ด้านบนเชื่อมโฟลเดอร์คลิปจากเครื่องโดยตรง จึงเพิ่มคลิปได้โดยไม่ต้อง build image ใหม่
ถ้ารันคอนเทนเนอร์เดิมโดยไม่ได้เชื่อมโฟลเดอร์ ให้คัดลอกคลิปเข้าเว็บที่กำลังรันก่อน:

```powershell
docker cp .\web\static\clips\. thai-sign-web:/app/web/static/clips/
```

ที่วางไฟล์ทั้งหมด (รวมคลิปสอนใช้เว็บในหน้าแรก) และรูปแบบ API ที่หน้าเว็บเรียก อยู่ใน [ASSETS.md](ASSETS.md)

## ไฟล์

| ไฟล์ | หน้าที่ |
| --- | --- |
| `learning_api.py` | เสิร์ฟหน้าเว็บ และเปิด REST API เชื่อมกับ OOP Backend (`/api/categories`, `/api/learn/*`, `/api/quiz/*`) |
| `server.py` | รับตัวเลือกการรันจาก `web/run.ps1` และเปิดเซิร์ฟเวอร์ |
| `static/index.html` | โครงหน้าเว็บ แถบเมนู และกล่องข้อความ |
| `static/style.css` | สไตล์ทั้งหมด รองรับจอคอม แท็บเล็ตแนวนอน/แนวตั้ง และมือถือ |
| `static/js/main.js` | จุดเริ่มต้น: โหลดรายการคำและความคืบหน้า แล้วเลือกหน้าตาม URL |
| `static/js/api.js` | เรียก API ของ OOP Backend (รูปแบบดูใน ASSETS.md) |
| `static/js/state.js` | ข้อมูลหมวดและคำ ซิงก์ความคืบหน้ากับเซิร์ฟเวอร์ และเก็บผลสอบใน localStorage |
| `static/js/camera.js` | เปิดกล้อง ส่งภาพไปทำนาย วาดจุดมือ และแปลผล |
| `static/js/ui.js` | ของที่ใช้ร่วมกัน: ไอคอน กล่องข้อความ toast |
| `static/js/pages/` | แต่ละหน้า: `home.js`, `lists.js` (เลือกหมวดเรียน/ทดสอบ), `learn.js`, `quiz.js` |
| `static/effects.js` | เอฟเฟกต์ที่ดัดแปลงจาก [Magic UI](https://github.com/magicuidesign/magicui) (MIT): พลุเต็มจอตอนทำครบหรือสอบผ่าน, พลุสั้นตอนผ่านคำ, ตัวเลขวิ่ง, ค่อย ๆ ปรากฏ |
| `static/mock.html`, `static/mock.js` | โหมดทดสอบ: กล้องจำลอง ผลทำนายจำลอง และแผงทางลัด |
| `static/fonts/` | ฟอนต์ Mitr (SIL Open Font License) |