# Docker Webcam API

เบราว์เซอร์เปิดเว็บแคมด้วย `getUserMedia()` แล้วส่งภาพ JPEG ของหนึ่งช่วงท่าพร้อมเวลาเก็บภาพไปยัง API ใน Docker ตัว API ใช้ MediaPipe หา landmark และเรียกโมเดล TorchScript ใน `webcam_demo/model` จากนั้นคืนผลเป็น JSON กล้องอยู่ฝั่งเบราว์เซอร์ จึงใช้ Docker Desktop บน Windows ได้โดยให้เบราว์เซอร์จัดการสิทธิ์กล้อง

## เปิดใช้งาน

เปิด Docker Desktop ในโหมด Linux containers แล้วรันจากโฟลเดอร์หลักของโปรเจกต์ อิมเมจใช้ Python 3.11 และ PyTorch แบบ CPU สำหรับ `linux/amd64`

```powershell
docker build --platform linux/amd64 -t thai-sign-webcam .
docker run --rm --name thai-sign-webcam -p 127.0.0.1:8000:8000 thai-sign-webcam
```

เปิด [หน้าทดลองเว็บแคม](http://localhost:8000/) แล้วกด **เปิดกล้อง** เพื่อดูเส้นข้อต่อมือจาก MediaPipe เลือกคำเป้าหมาย แล้วกด **เริ่มรอบทดสอบ** หรือ `Space` โปรแกรมให้เตรียมตัว 1.5 วินาที ตามด้วยช่วงทำท่า 2 วินาที พร้อมแสดงเวลาที่เหลือ จากนั้นจะแสดงคำทำนาย ความมั่นใจ และคะแนนคำเป้าหมาย กด `Esc` เพื่อปิดกล้อง

กด **ข้อมูลที่ส่งและผลจาก API** เพื่อดูโครงสร้าง request และ JSON ที่ API ส่งกลับ ดู schema ของ HTTP ได้ที่ [Swagger UI](http://localhost:8000/docs) หรือ [OpenAPI JSON](http://localhost:8000/openapi.json) ตัวอย่างอยู่ใน [webcam_client.html](webcam_client.html)

ปิด container ด้วย `docker stop thai-sign-webcam`

## เส้นทาง HTTP

| Method และ path | หน้าที่ |
|---|---|
| `GET /health` | ตรวจว่า service พร้อมใช้งาน คืน `{"status":"ready"}` |
| `GET /api/v1/model` | ดู `classes`, `null_index`, `confidence_threshold`, ขนาด input และ `model_sha256` ของไฟล์ TorchScript |
| `POST /api/v1/predict` | ส่งภาพหนึ่งช่วงท่าและรับผลทำนายหนึ่งชุด |

## ภาพสดพร้อมเส้น MediaPipe

เปิด WebSocket ที่ `/api/v1/preview` ผ่าน `ws://` บน localhost หรือ `wss://` บน HTTPS ส่ง JPEG จากกล้องทีละเฟรมเป็นไบนารี โดยใช้ภาพตามมุมกล้องเดิม แต่ละด้านไม่เกิน 1,280 พิกเซล และขนาดข้อมูลไม่เกิน 300,000 ไบต์

แต่ละข้อความที่ส่งจะได้รับ JPEG ไบนารีกลับมาหนึ่งภาพ ภาพตอบกลับพลิกเป็นมุมกระจกและวาดเฉพาะจุดและเส้นข้อต่อมือจาก MediaPipe รอภาพตอบกลับก่อนส่งเฟรมถัดไป หากใช้ reverse proxy ให้เปิด WebSocket upgrade สำหรับเส้นทางนี้และส่งต่อ host ของหน้าเว็บเพื่อให้ origin ตรงกัน

## Input ของ `POST /api/v1/predict`

ส่ง `Content-Type: application/json` ประกอบด้วย `frames` จำนวน 2–60 เฟรม ตัวอย่างนี้ย่อค่า base64 เพื่อให้เห็นโครงสร้าง

```json
{
  "frames": [
    {"timestamp_ms": 0, "jpeg_base64": "<ภาพ JPEG เฟรมแรกในรูป base64>"},
    {"timestamp_ms": 100, "jpeg_base64": "<ภาพ JPEG เฟรมถัดไปในรูป base64>"}
  ]
}
```

| Field | รูปแบบ |
|---|---|
| `timestamp_ms` | ตัวเลขตั้งแต่ 0 ขึ้นไป หน่วยมิลลิวินาที เรียงเพิ่มขึ้นตามเวลาจับภาพ เช่น `performance.now() - startedAt` |
| `jpeg_base64` | ข้อมูล JPEG เป็น base64 ยาวไม่เกิน 400,000 ตัวอักษรต่อเฟรม ส่งเฉพาะส่วนหลัง `data:image/jpeg;base64,` แต่ละด้านของภาพยาวได้สูงสุด 1,280 พิกเซล |

จับภาพให้เห็นใบหน้า ไหล่ และมือ ใช้ช่วงประมาณ 2 วินาทีที่ 10 เฟรมต่อวินาที และส่งภาพตามมุมกล้องเดิม หากต้องการภาพตัวอย่างแบบกระจก ให้พลิกเฉพาะ `<video>` ที่แสดงบนจอ แต่ละ request ทำนายจากเฟรมที่ส่งมาด้วยกัน API จะปรับลำดับ landmark เป็น 48 เฟรมก่อนเข้าโมเดล

## Output ของ `POST /api/v1/predict`

HTTP `200` คืน `status` เป็น `predicted` เมื่อโมเดลประมวลผลสำเร็จ ตัวอย่างนี้แสดงเฉพาะสองค่าจาก `probabilities` เพื่อย่อผล

```json
{
  "status": "predicted",
  "prediction": {
    "sign_id": "ขอบคุณ_เปิดมือสองข้าง",
    "thai": "ขอบคุณ",
    "raw_sign_id": "ขอบคุณ_เปิดมือสองข้าง",
    "raw_confidence": 0.91,
    "rejected_low_confidence": false,
    "probabilities": [0.01, 0.02]
  }
}
```

| Field | วิธีใช้บนเว็บ |
|---|---|
| `sign_id`, `thai` | ใช้ `sign_id` จับคู่รูปท่าหรือคำเป้าหมาย และใช้ `thai` แสดงชื่อคำ คำเดียวกันอาจมีหลาย `sign_id` |
| `raw_sign_id`, `raw_confidence` | ท่าอันดับหนึ่งและคะแนนช่วง `0–1` ก่อนใช้ threshold คูณ 100 เมื่อต้องการแสดงเป็นเปอร์เซ็นต์ |
| `rejected_low_confidence` | เมื่อเป็น `true` โมเดลคืนคลาส `null_act` ใน `sign_id` และยังคืนท่าอันดับหนึ่งใน `raw_sign_id` โมเดลเดโมมี threshold `0.0` |
| `probabilities` | คะแนนครบ 52 คลาส เรียงตาม `classes[].index` จาก `GET /api/v1/model` เช่น `probabilities[target.index]` สำหรับคะแนนท่าเป้าหมาย |

ถ้า MediaPipe ไม่พบมือเลยตลอดช่วงภาพที่ส่งมา จะได้ HTTP `200` พร้อม `{"status":"no_hands","prediction":null}` ถ้าโมเดลทายเป็น `null_act` หลังจากตรวจพบมือ ผลยังใช้ `status: "predicted"` และมีรายละเอียดใน `prediction`

ถ้าข้อมูลผิดรูปแบบ เช่น JPEG อ่านไม่ได้หรือเวลาซ้ำกัน จะได้ HTTP `422` พร้อม `{"detail":"ข้อความอธิบายข้อผิดพลาด"}`

## เชื่อมกับเว็บของเพื่อน

ใช้ `getUserMedia({ video: true, audio: false })` จับภาพผ่าน `<canvas>` และส่ง `JSON.stringify({ frames })` ด้วย `fetch('/api/v1/predict', ...)` ตามตัวอย่างในหน้าทดลอง ให้เว็บเสิร์ฟเส้นทาง `/api/v1/` ผ่าน origin เดียวกันแล้วส่งต่อไปยัง container เช่นผ่าน reverse proxy เบราว์เซอร์เปิดกล้องได้บน `localhost` หรือ HTTPS และผู้ใช้ต้องให้สิทธิ์กล้อง [เอกสาร getUserMedia](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)

## วัดเวลาตอบกลับบนคอมและมือถือ

1. เปิดเดโมบนอุปกรณ์ที่จะวัด สำหรับมือถือที่เข้าเซิร์ฟเวอร์อีกเครื่อง ให้เข้าผ่าน HTTPS ที่เบราว์เซอร์เชื่อถือ
2. ใช้เซิร์ฟเวอร์ รุ่นโมเดล และชุดท่าเดียวกันเพื่อเปรียบเทียบอุปกรณ์ จดรุ่นอุปกรณ์ เบราว์เซอร์ เครือข่าย และสภาพแสงของแต่ละชุดไว้คู่กับ CSV
3. เปิดกล้อง ทำท่าทีละรอบ และเปิด **ผลวัดเวลาตอบกลับ** เพื่อดูจำนวนรอบ มัธยฐาน และ P95 แยกตามผลได้คำทำนายและไม่พบมือ ดาวน์โหลดย้อนหลังจากแท็บเดิมก่อนรีเฟรชเพื่อเริ่มชุดวัดใหม่

| คอลัมน์ใน CSV | ความหมาย |
|---|---|
| `api_ms` | จากเริ่มส่งคำขอจนเบราว์เซอร์อ่านและแปลง JSON ที่ตอบกลับเสร็จ รวมการส่งข้อมูลและเวลาประมวลผลฝั่งเซิร์ฟเวอร์ |
| `end_to_end_ms` | จากเวลาจับเฟรมสุดท้ายจนถึงเฟรมหลังอัปเดตผลบนหน้าเว็บ โดยใช้รอบวาดของเบราว์เซอร์ประมาณเวลาที่ผลปรากฏ |
| `result` | `predicted` คือโมเดลคืนผล และ `no_hands` คือ API รายงานว่าไม่พบมือ |
| `model_sha256`, `model_sequence_frames`, `model_confidence_threshold` | ไฟล์โมเดลและค่าตั้งของเดโมที่ใช้ในชุดวัด |

P95 ใช้ค่าลำดับที่ปัดขึ้นจาก `0.95 × จำนวนรอบ` หลังเรียงเวลาจากน้อยไปมาก รอบที่ยกเลิก สลับแท็บ จับภาพไม่ครบ หรือ API ตอบข้อผิดพลาดจะไม่อยู่ใน CSV ไฟล์ CSV มีเฉพาะผลการวัดและข้อมูลกำกับการทดลอง

## ตรวจ API โดยไม่ใช้กล้อง

ขณะ container ทำงาน ให้เปิด PowerShell อีกหน้าต่างที่โฟลเดอร์หลักแล้วรันคำสั่งนี้ โปรแกรมตรวจ schema รายการคลาส ผลจาก JPEG ภาพว่าง ภาพสดผ่าน WebSocket และการปฏิเสธ input ที่ผิดรูปแบบ

```powershell
Get-Content -Raw .\webcam_demo\check_webcam_api.py | docker exec -i thai-sign-webcam python -
```
