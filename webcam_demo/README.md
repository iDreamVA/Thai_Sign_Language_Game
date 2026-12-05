# Test Webcam Thai Sign Language

เปิดโฟลเดอร์นี้ใน VS Code แล้วเลือก Python interpreter เป็น `.venv/Scripts/python.exe` กด F5 เพื่อรันด้วย launch configuration ที่เตรียมไว้ (ใช้ส่วนขยาย Python และ Python Debugger ของ VS Code)
รันใน PowerShell จากโฟลเดอร์นี้

```powershell
.\.venv\Scripts\python.exe app.py
```

หรือใช้ `./run.ps1` โปรแกรมจะแสดงภาพเว็บแคม เส้นข้อต่อมือ ชื่อคำภาษาไทย และเปอร์เซ็นต์ความมั่นใจ เริ่มทำนายอัตโนมัติเมื่อเก็บภาพครบประมาณ 2 วินาที แล้วอัปเดตทุกประมาณ 0.3 วินาที กด Space เพื่อล้างช่วงท่าเดิม กด Esc หรือปุ่มปิดกล้องเพื่อออก

นั่งให้เห็นใบหน้า ไหล่ และมือทั้งสองข้าง ทำทีละคำให้จบในช่วงประมาณ 2 วินาที ถ้าใช้กล้องอีกตัวหรือทำท่าช้าลง

```powershell
.\.venv\Scripts\python.exe app.py --camera 1 --window-seconds 3
```

โฟลเดอร์ `model` มี TorchScript ของ Plain LSTM โหมด `geometry_motion` รองรับ 52 คลาส รายชื่อคำดูใน `model/metadata.json` ค่าเริ่มต้นของเดโมใช้ 48 เฟรมและ threshold `0.0` หากต้องการใช้ค่าจากการประเมิน 30 เฟรมและ threshold `0.15` ให้ระบุ `--model-dir ..\bundle\tsl51_plain_lstm_bundle` [รายละเอียดโมเดล](../bundle/README.md)

## หมวดคำศัพท์

ถ้าเปิด PowerShell จากโฟลเดอร์โปรเจกต์หลัก ให้ `cd webcam_demo` ก่อน แล้วใช้คำสั่งต่อไปนี้เพื่อดูหมวดและรูปท่า

```powershell
.\run.ps1 --list-categories
.\run.ps1 --list-words --category family
.\run.ps1 --list-words --category greetings
```

เปิดกล้องเฉพาะหมวดที่ต้องการ เช่น บทเรียนทักทายและมารยาท

```powershell
.\run.ps1 --category greetings
```

| `--category` | ชื่อบทเรียนภาษาอังกฤษ | ชื่อบทเรียนภาษาไทย | คำศัพท์ | จำนวนท่า |
|---|---|---|---|---:|
| `greetings` | Greetings and Courtesy | ทักทายและมารยาท | สวัสดี (วัยเดียวกันหรืออายุน้อยกว่า), สบายดี (ทั่วไป), ขอบคุณ (เปิดมือสองข้าง), ขอโทษ (วัยเดียวกันหรืออายุน้อยกว่า) | 4 |
| `questions` | Basic Questions | คำถามในบทสนทนา | ทำไม, ที่ไหน, อะไร | 3 |
| `family` | Introductions and Family | แนะนำตัวและครอบครัว | ฉัน (2 ท่า), คุณ, ชื่อ, น้อง, พี่, ยาย, แฟน, แม่, แมว | 10 |
| `daily` | Daily Activities | กิจกรรมในชีวิตประจำวัน | กิน, ทำงาน, เที่ยว, เรียน, ไป, อยู่บ้าน | 6 |
| `feelings` | Feelings and Physical States | ความรู้สึกและอาการทางกาย | ดี, ชอบ, ง่วง, กลัว, เหงา, เหนื่อย, ร้อน (สองมือ), โกรธ | 8 |
| `places` | Places | สถานที่รอบตัว | กรุงเทพ, ตลาด, บ้าน, โรงเรียน | 4 |
| `time` | Days and Time | วันและเวลา | วันนี้, พรุ่งนี้, เช้า, วันหยุด | 4 |
| `life` | Life Events and Relationships | ชีวิตและความสัมพันธ์ | เกิด, แต่งงาน, โสด, ด้วยกัน | 4 |
| `food` | Food | อาหารในชีวิตประจำวัน | ข้าว, ไข่, ขนมปัง | 3 |
| `communication` | Communication | ภาษามือและการสื่อสาร | ภาษามือ, หูหนวก, ถาม, เรียก, อย่า | 5 |

10 บทเรียนมี 50 คำ และ 51 ท่าที่ระบบรองรับเมื่อนับ `ฉัน` แยกเป็นสองท่า ใช้ `--list-words --category` เพื่อดู `sign_id` ของแต่ละท่า

โปรแกรมพิมพ์รายชื่อคำของหมวดตอนเริ่ม และพิมพ์ผลพร้อมค่าความมั่นใจเมื่อทายได้คำใหม่ในหมวด ถ้าคำที่โมเดลทายอยู่นอกหมวด หน้าต่างกล้องจะแสดง `ไม่พบคำในหมวดนี้`

### ผลการตรวจหมวดและรูปท่า

**การจัดหมวด** บทเรียนจัดตามสถานการณ์ที่ผู้เรียนจะหยิบคำมาฝึกด้วยกันได้ เช่น ใช้คำถามกับเวลา สถานที่ หรือกิจกรรม ส่วนพจนานุกรมเกษตรศาสตร์จัดรายการตามชนิดคำ [พจนานุกรมดิจิทัลภาษามือไทย ม.เกษตรศาสตร์](https://pirun.ku.ac.th/~fhumalt/THSL/THSL/html/nav_en/THSL_notes_e.htm)

**คำที่ย้าย** ย้าย `ถาม` และ `เรียก` ไป `communication` เพราะใช้โต้ตอบกับคนอื่น และย้าย `อย่า` ไปด้วยเพราะใช้ห้ามหรือบอกให้หยุด TSL‑51 จัดสองคำแรกเป็นกริยาปฏิสัมพันธ์และจัด `อย่า` เป็นคำสั่งเชิงปฏิเสธ ชื่อ `Feelings and Physical States` ครอบคลุมคำบอกสภาพอย่าง `ง่วง` `เหนื่อย` และ `ร้อน` รวมถึงคำแสดงความรู้สึกอย่าง `กลัว` และ `โกรธ` [รายการรูปท่าและหมวดของ TSL‑51](https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51/blob/main/README.md#thai-sign-language-gestures) · [รายการ อย่า ของสมาคมฯ](https://www.th-sl.com/en/20585/)

| คำ | รูปท่าที่กล้องรองรับ | รูปอ้างอิงเพิ่มเติม |
|---|---|---|
| ฉัน | `ฉัน_var_1` วางมือที่อก ใช้สุภาพหรือทั่วไป · `ฉัน_var_2` ชี้ตัวเอง ใช้กับคนสนิท | คลิปของสมาคมฯ ที่ใช้ชื่อไทยว่า `ฉัน` `ดิฉัน` และ `ผม (ฉัน)` แสดงท่ามือแตะที่อกคล้ายกัน จึงนับสองรูปตามคลาสที่ยืนยันได้ [ฉัน](https://www.th-sl.com/2323/) · [ดิฉัน](https://www.th-sl.com/18228/) · [ผม (ฉัน)](https://www.th-sl.com/18235/) · [คำอธิบายทั้งสองรูปใน TSL‑51](https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51/blob/main/README.md#nature-of-data) |
| ร้อน | `ร้อน_สองมือ` [คลิปท่าที่ 1](https://www.th-sl.com/7399/) | รูปมือเดียว [คลิปท่าที่ 2](https://www.th-sl.com/7410/) |

**ขอบเขตการยืนยัน** รูปท่าของ `ฉัน` ในชุดข้อมูลบอกความสนิทและบริบทการใช้ งานของ Woodward เปรียบเทียบผู้ใช้ต่างรุ่นและภาษามือดั้งเดิมในกรุงเทพฯ กับเชียงใหม่ ข้อมูลครอบคลุมความต่างระดับชุมชน การระบุช่วงอายุสำหรับคำอื่นต้องมีหลักฐานรายคำ [Woodward, Sign Language Studies 92](https://www.cslds.org/v4/resources/InternalAdmin/publicationPJAP/49/_Woodward_1997_ModernStandardThaiSigLang_.pdf)

รายการต่อไปนี้เป็นคลิปสำหรับเทียบเลขท่าของพจนานุกรมกับเลข `var_` ในชุดข้อมูล

- `ไป` [ท่าที่ 1](https://www.th-sl.com/29131/) · [ท่าที่ 2](https://www.th-sl.com/23813/) · [ท่าที่ 3](https://www.th-sl.com/19224/)
- `ไข่` [ท่าที่ 1](https://www.th-sl.com/29237/) · [ท่าที่ 2](https://www.th-sl.com/42406/)
- `หูหนวก` [หูหนวก](https://www.th-sl.com/17695/) · [หูหนวก ท่าที่ 1](https://www.th-sl.com/20090/)

## ฝึกตามท่าอ้างอิง

เปิด Notebook ใน `train_colab` แล้วรันเซลล์ช่วงตั้งค่าถึงเตรียม landmark จากนั้นรันหัวข้อ **8. ฝึกตามท่าอ้างอิง** ท้ายไฟล์ ดาวน์โหลด `lesson_references.npz` มาวางในโฟลเดอร์ `webcam_demo` ชุดเริ่มต้นมีคำว่า «สวัสดี» และ «ขอบคุณ» ดูคะแนนด้วยคำสั่งนี้ในโฟลเดอร์ดังกล่าว

```powershell
.\run.ps1 --target "ขอบคุณ" --references .\lesson_references.npz
```

กด Space เพื่อบันทึกทีละท่า โปรแกรมเทียบรูปมือและเส้นทางของข้อมือกับคลิปอ้างอิงของคำที่เลือก ระยะที่น้อยลงให้เปอร์เซ็นต์ความคล้ายสูงขึ้น ผลรายรอบบันทึกใน `sessions` เติม `--score-only` เพื่อพิมพ์เฉพาะเปอร์เซ็นต์และหยุดบันทึก CSV

ดูอัตราผ่านของคลิปตรงคำ อัตราผ่านผิดของคำอื่น และจำนวนคลิปที่จับจุดได้ไม่พอใน `lesson_evaluation.csv` คะแนนความคล้ายอาศัยรูปมือ ตำแหน่ง และลำดับการเคลื่อนไหวตามเกณฑ์ที่ปรับด้วยข้อมูล TSL‑51 การใช้เป็นคะแนนความถูกต้องทางภาษามือต้องตรวจเทียบกับผลประเมินของผู้เชี่ยวชาญ

## ตรวจโมเดลทีละคำ

ถ้าทำท่าชี้แล้วระบบทายเป็น «ดี» ให้ตั้งคำจริงของท่าที่ต้องการ เช่น «คุณ» แล้วเพิ่ม `--save-landmarks` เพื่อเก็บพิกัดของรอบนั้น คำสั่งนี้ใช้ตั้งค่า 30 เฟรมจาก bundle เดิมให้ตรงกับการทดสอบใน Colab

```powershell
.\run.ps1 --model-dir ..\bundle\tsl51_plain_lstm_bundle --target "คุณ" --save-landmarks
```

ชื่อไฟล์พิกัดแต่ละรอบอยู่ในคอลัมน์ `landmark_file` ของผลทดสอบ สคริปต์ด้านล่างสรุปจำนวนเฟรมที่ใช้คำนวณรูปนิ้วได้ ความตรง และระยะยื่นตามแนวฝ่ามือของแต่ละนิ้ว เปลี่ยนชื่อไฟล์เป็นไฟล์จริงใน `sessions` สามารถส่งหลายไฟล์เพื่อเทียบรอบชี้และรอบชูนิ้วโป้งได้

```powershell
.\.venv\Scripts\python.exe -X utf8 finger_geometry.py .\sessions\point_landmarks.csv .\sessions\thumb_landmarks.csv
```

ไฟล์นี้บันทึกพิกัดกับเวลาที่จับเฟรม การนำไปเทรนควรยืนยันคำจริงและรูปท่าก่อนใช้

ถ้าต้องการซ้อมคำเดียวและดูเปอร์เซ็นต์ต่อรอบ ให้ใช้คำสั่งนี้จากโฟลเดอร์ `webcam_demo`

```powershell
.\.venv\Scripts\python.exe -X utf8 app.py --target "ขอบคุณ" --score-only
```

คลิกหน้าต่างกล้องแล้วกด Space เตรียมตัว 1.5 วินาที จากนั้นทำท่าหนึ่งครั้งในช่วง 2 วินาที เทอร์มินัลจะแสดงคะแนนที่โมเดลให้คำว่า “ขอบคุณ” เช่น `82.4%` เมื่อได้ภาพครบ กด Space เพื่อซ้อมอีกรอบ หรือ Esc เพื่อปิด คะแนนนี้ใช้ดูว่าโมเดลเชื่อว่าท่าที่เห็นเป็นคำเป้าหมายแค่ไหน การให้คะแนนความถูกต้องของรูปท่าต้องใช้เกณฑ์เพิ่ม โหมดนี้แสดงผลโดยไม่สร้าง CSV

เปิด Terminal ใหม่ใน VS Code แล้วรันคำสั่งต่อไปนี้ หากเริ่มจากโฟลเดอร์โปรเจกต์หลัก ให้พิมพ์ `cd webcam_demo` ก่อน

```powershell
.\.venv\Scripts\python.exe -X utf8 app.py --target "ขอบคุณ" --trials 10
```

กล้องจะแสดงคำเป้าหมาย กด Space หรือปุ่มเริ่มรอบ จากนั้นเตรียมตัว 1.5 วินาทีและทำท่าหนึ่งครั้งในช่วงเก็บภาพ 2 วินาที โปรแกรมจะทำนายหนึ่งครั้ง บอกชื่อท่าที่เลือก เปอร์เซ็นต์ความมั่นใจ คะแนนของคำเป้าหมาย และผลตรงหรือไม่ตรง กด Space เพื่อทำรอบถัดไปจนครบ 10 รอบ ปิดหน้าต่างก่อนเปลี่ยนคำ

```powershell
.\.venv\Scripts\python.exe -X utf8 app.py --target "สวัสดี" --trials 10
.\.venv\Scripts\python.exe -X utf8 app.py --target "สบายดี" --trials 10
.\.venv\Scripts\python.exe -X utf8 app.py --list-words
```

ให้รันทีละคำสั่ง ถ้าคำไทยหนึ่งคำมีหลายรูปท่า เช่น ฉัน ให้ระบุ sign_id เต็ม

```powershell
.\.venv\Scripts\python.exe -X utf8 app.py --target "ฉัน_var_1" --trials 10
```

โมเดลจำแนกครบ 52 คลาสแล้วเทียบผลกับ sign_id ของคำเป้าหมาย ผลแต่ละรอบถูกบันทึกใน `sessions/*_word_test.csv` รวมคะแนนคำเป้าหมาย จำนวนเฟรม และผลตรงคำ ค่าความมั่นใจสูงยังเกิดขึ้นเมื่อทายผิดได้ คำเป้าหมายเป็นป้ายกำกับที่ผู้ทดสอบระบุ จึงควรให้ผู้ใช้ภาษามือช่วยตรวจว่าท่าที่ทำตรงกับรูปท่าในชุดข้อมูลด้วย

สัดส่วนตรงคำเป้าหมายจากการทำคำนั้นซ้ำแสดงการตรวจพบคำในเงื่อนไขที่ทดลอง การประเมิน precision/F1 ต้องมีทั้งคำนี้ คำอื่น และช่วงพัก เพื่อวัดการทายคำนี้ผิดโอกาสด้วย ทดลองหลายผู้เซ็น แสงและระยะกล้องต่างกัน และเก็บแต่ละคำจำนวนใกล้เคียงกันเพื่อประเมินการใช้งานจริง

ตรวจผลชุดทดสอบของ Plain LSTM ครบทุกคำ พร้อมดูคำที่สับสนบ่อย

```powershell
.\.venv\Scripts\python.exe -X utf8 review_model.py --bundle ..\bundle\tsl51_plain_lstm_bundle --output .\reports\plain_lstm_word_report.csv
```

รายงานจะอยู่ใน `reports/plain_lstm_word_report.csv` คอลัมน์ recall คือสัดส่วนคลิปของคำนั้นที่ทายถูก ส่วน precision คือสัดส่วนที่ถูกเมื่อโมเดลทายเป็นคำนั้น F1 สรุปสองค่านี้ ชุดทดสอบ `tsl51_user` มี 391 คลิปจากผู้เซ็นคนเดียว โมเดลได้ accuracy 53.20% และ macro-F1 52.84% เมื่อใช้ threshold `0.15` [ผลการประเมิน](../bundle/tsl51_plain_lstm_bundle/metrics.json)

เปอร์เซ็นต์บนจอคือ softmax confidence ของคำที่โมเดลเลือก คะแนนความถูกต้องของการทำท่าต้องมีข้อมูลอ้างอิงหรือเกณฑ์คุณภาพท่าเพิ่มเติม ผลผ่านเว็บแคมขึ้นกับแสง มุมกล้อง ผู้เซ็น และการตัดช่วงท่า โมเดลนี้เรียนจากคลิปทีละคำ จึงให้ทำทีละท่าสำหรับการทดลอง

ภาพพรีวิวกลับซ้ายขวาเพื่อดูเหมือนกระจก การสกัด landmark และทำนายใช้ภาพต้นฉบับ โปรแกรมประมวลผลภาพในเครื่อง ภาพอยู่ในหน่วยความจำระหว่างเปิดโปรแกรม

## ติดตั้งใหม่

ใช้ Python 3.11 สำหรับ MediaPipe Holistic รุ่นที่ระบุใน requirements

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py --self-check
```

หากใช้ `uv` สามารถติดตั้ง Python และแพ็กเกจแยกในโฟลเดอร์นี้ได้

```powershell
uv python install 3.11 --install-dir .python
uv venv --python .python\cpython-3.11-windows-x86_64-none\python.exe .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

## จุด landmark ที่ส่งเข้าโมเดล

ใช้ `tsl_preprocess.py` และ `tsl_inference.py` เรียงจุด 54 จุดตาม metadata เป็นมือซ้าย 21 จุด มือขวา 21 จุด pose 11–16 และใบหน้า 105, 70, 300, 334, 61, 291 ตามลำดับในคำอธิบายชุดข้อมูล ถ้าจับจุดไม่ได้ใช้ NaN แล้วแปลงเป็น 216 ฟีเจอร์ต่อเฟรม โดยใช้จำนวนเฟรมจาก metadata ของโมเดลที่เลือก

อ้างอิง [TSL-51 landmark extraction](https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51/blob/main/README.md#landmark-extraction-mediapipe) และ [MediaPipe Holistic](https://chuoling.github.io/mediapipe/solutions/holistic.html)

## Windows: Tk DLL blocked by Application Control

The app automatically uses an OpenCV window if Tk cannot load. Select it explicitly with:

```powershell
.\.venv\Scripts\python.exe -X utf8 app.py --ui opencv
```

The OpenCV window supports live predictions and `--target` / `--trials` CSV recording. Focus the window and press Space to reset or start a trial; press Esc or close the window to quit. `--ui tk` requires working Tk DLLs. No Windows security policy changes are needed for the OpenCV backend.

`--list-words`, `--self-check`, and `check_pipeline.py` do not require Tk. A `.pt` model is a binary TorchScript file; use `--self-check` to validate it instead of opening it as text.
