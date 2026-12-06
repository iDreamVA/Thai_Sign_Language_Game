# เว็บฝึกภาษามือไทย

หน้าเว็บตามดีไซน์ Figma ใช้ระบบจับจุดมือจาก `webcam_demo` และโมเดล TorchScript ใน `bundle/tsl51_finger_geometry_bundle`

- หน้าเว็บ: HTML + CSS + JavaScript ธรรมดา ไม่ต้อง build อยู่ใน `web/static/`
- Backend: `app.py` เสิร์ฟหน้าเว็บและ API โค้ดที่ใช้ทำนายและจัดการบทเรียนอยู่ใน `backend/`

## วิธีรัน

เปิด Docker Desktop ในโหมด Linux containers แล้วรันจากโฟลเดอร์หลัก

```powershell
docker build --platform linux/amd64 -t thai-sign-web .
docker run --rm --name thai-sign-web -p 127.0.0.1:8000:8000 thai-sign-web
```

ถ้ารันด้วย Python ให้สร้าง `.venv` ตาม README หลัก แล้วติดตั้งไลบรารี backend จาก `requirements.txt` ที่โฟลเดอร์หลัก

```powershell
uv pip install --python .\webcam_demo\.venv\Scripts\python.exe -r .\requirements.txt
.\web\run.ps1
```

เปิด http://127.0.0.1:8000 ในเบราว์เซอร์ (Chrome หรือ Edge) แล้วกด "อนุญาต" ตอนเบราว์เซอร์ขอใช้กล้อง

## โหมดทดสอบ (mock)

เปิด http://127.0.0.1:8000/mock.html เพื่อลองทุกหน้าโดยไม่ใช้กล้องจริงและโมเดลจริง กดปุ่ม "ทดสอบ" มุมขวาบนเพื่อเปิดแผงเลือกผลของกล้อง
(ไม่มีมือ / ทำท่าถูก / ใกล้แล้ว / ทำท่าผิด) และทางลัด เช่น ผ่านทุกคำในหมวด สอบผ่านทุกหมวด ล้างความคืบหน้า
ความคืบหน้าในโหมดนี้แยกจากเวอร์ชันจริง เวอร์ชันจริงยังเป็น index.html เหมือนเดิม

## ทำงานยังไง

1. เบราว์เซอร์เล่นภาพสดจากกล้อง แล้วส่งเฟรมล่าสุดเป็น JPEG (ด้านยาวไม่เกิน 512 พิกเซล) ไปที่ `POST /api/frame` เมื่อคำขอก่อนหน้าจบ
2. เซิร์ฟเวอร์ใช้ MediaPipe จาก `webcam_demo/camera.py` หาจุดมือ แขน และหน้า ใช้ข้อมือและการเคลื่อนที่ข้ามเฟรมช่วยแยกซ้าย–ขวา และเว้นช่วงค้นหามือสำรองเมื่อค้นหาไม่เจอ
3. เก็บท่าย้อนหลัง 2 วินาที แล้วให้ LSTM ทำนายทุก 0.3 วินาที (เหมือน `LiveRecognitionSession`)
4. แถบด้านล่างแสดงความมั่นใจล่าสุดของโมเดลสำหรับคำเป้าหมาย เกณฑ์ผ่านคือ 50% (`PASS_SCORE` ใน `backend/curriculum.py`) แบบทดสอบทั้งหมวดต้องถูก 50% ขึ้นไป

ทั้งสองหน้าใช้รายการเดิม 10 หมวด 50 คำจาก `webcam_demo/sign_catalog.py` และเลือกหนึ่งรูปท่าต่อคำจากค่า F1 ใน `tsl51_user_per_class.csv` ใน bundle คำว่า «ฉัน» ใช้ท่าวางมือที่อก (`ฉัน_var_1`) ให้ใช้รูปท่านี้ในคลิปตัวอย่างด้วย

แบบทดสอบจะสุ่มลำดับคำในหมวด แล้วขึ้นคำให้ทำท่าทีละคำ (ไม่มีคลิปให้ดู)

ความคืบหน้าบนหน้าเว็บเก็บใน `localStorage` ของเบราว์เซอร์ ส่วน API `/api/categories`, `/api/learn` และ `/api/quiz` ของ backend ใช้ `progress.json`

## คลิปตัวอย่างท่า

repo นี้ยังไม่มีคลิปท่า ช่อง "ดูท่า" จึงขึ้นว่ายังไม่มีคลิป ถ้ามีคลิปให้วางไฟล์ชื่อตามคำไว้ที่
`web/static/clips/` เช่น `web/static/clips/สวัสดี.mp4` (รองรับ .mp4 .webm .mov) แล้วรีเฟรชหน้าเว็บ

ที่วางไฟล์ทั้งหมด (รวมคลิปสอนใช้เว็บในหน้าแรก) และรูปแบบ API ที่หน้าเว็บเรียก อยู่ใน [ASSETS.md](ASSETS.md)

## ไฟล์

| ไฟล์ | หน้าที่ |
| --- | --- |
| `../app.py` | เสิร์ฟหน้าเว็บ, `GET /api/words` รายการหมวดและคำ, `POST /api/frame` ให้คะแนนของคำเป้าหมาย |
| `server.py` | เรียก backend ผ่าน `web/run.ps1` |
| `static/index.html` | โครงหน้าเว็บ แถบเมนู และกล่องข้อความ |
| `static/style.css` | สไตล์ทั้งหมด รองรับจอคอม แท็บเล็ตแนวนอน/แนวตั้ง และมือถือ |
| `static/js/main.js` | จุดเริ่มต้น: โหลดรายการคำ แล้วเลือกหน้าตาม URL |
| `static/js/api.js` | เรียก API ของ backend (รูปแบบดูใน ASSETS.md) |
| `static/js/state.js` | ข้อมูลหมวดและคำ และความคืบหน้าใน localStorage |
| `static/js/camera.js` | เปิดกล้อง ส่งภาพไปทำนาย วาดจุดมือ และแปลผล |
| `static/js/ui.js` | ของที่ใช้ร่วมกัน: ไอคอน กล่องข้อความ toast |
| `static/js/pages/` | แต่ละหน้า: `home.js`, `lists.js` (เลือกหมวดเรียน/ทดสอบ), `learn.js`, `quiz.js` |
| `static/effects.js` | เอฟเฟกต์ที่ดัดแปลงจาก [Magic UI](https://github.com/magicuidesign/magicui) (MIT): พลุเต็มจอตอนทำครบหรือสอบผ่าน, พลุสั้นตอนผ่านคำ, ตัวเลขวิ่ง, ค่อย ๆ ปรากฏ |
| `static/mock.html`, `static/mock.js` | โหมดทดสอบ: กล้องจำลอง ผลทำนายจำลอง และแผงทางลัด |
| `static/fonts/` | ฟอนต์ Mitr (SIL Open Font License) |
