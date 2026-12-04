# โมเดลรู้จำภาษามือไทย TSL-51

## ผลการเทรนล่าสุดของ Plain LSTM

โมเดลล่าสุดอยู่ใน `tsl51_plain_lstm_bundle` เป็น **LSTM ชั้นเดียวทิศทางเดียว** ใช้ฟีเจอร์ `geometry_motion` เก็บไฟล์จากการเทรนครบ 16 ไฟล์ และมี TorchScript ตรงกับ [โมเดลที่เดโมใช้](../webcam_demo/model/model.torchscript.pt)

| รายการ | ผลของ Plain LSTM | แหล่งข้อมูล |
| --- | --- | --- |
| ชุดข้อมูล | `Namonpas/thai-sign-language-tsl51` ที่ revision `6d3dde16db90e5cc10c6fd5e8a36e3be18a68df5` | [metadata.json](tsl51_plain_lstm_bundle/metadata.json) |
| สถาปัตยกรรม | LSTM ทิศทางเดียว 1 ชั้น · hidden size 128 · พารามิเตอร์ 282,164 ตัว | [metadata.json](tsl51_plain_lstm_bundle/metadata.json) |
| อินพุตและเอาต์พุต | รับ 30 เฟรม × 216 ฟีเจอร์ต่อคลิป ขยายเป็น 408 ฟีเจอร์ต่อเฟรมภายในโมเดล คืน logits ที่ปรับด้วย temperature สำหรับ 52 คลาส รวม `null_act` | [metadata.json](tsl51_plain_lstm_bundle/metadata.json) |
| ค่าตั้งต้นการเทรน | Seed `42` · batch size `64` · learning rate เริ่มต้น `0.001` · สูงสุด 50 epochs · patience 8 epochs · expert validation fraction `0.20` | [metadata.json](tsl51_plain_lstm_bundle/metadata.json) |
| Checkpoint ที่เลือก | Epoch **7** จากประวัติ 15 epochs ของโหมด `geometry_motion` | [metrics.json](tsl51_plain_lstm_bundle/metrics.json), [geometry_motion_history.csv](tsl51_plain_lstm_bundle/geometry_motion_history.csv) |
| Expert validation | Accuracy **100.00%** · macro-F1 **1.0000** · 201 คลิป | [ablation.csv](tsl51_plain_lstm_bundle/ablation.csv), [metrics.json](tsl51_plain_lstm_bundle/metrics.json) |
| Test `tsl51_user` (argmax) | Accuracy **54.48%** · macro-F1 **0.5386** · 391 คลิป | [metrics.json](tsl51_plain_lstm_bundle/metrics.json) |
| Test `tsl51_user` (threshold `0.15`) | Accuracy **53.20%** · macro-F1 **0.5284** · 391 คลิป | [metrics.json](tsl51_plain_lstm_bundle/metrics.json) |
| เวลา inference บน CPU | มัธยฐาน **1.38 ms** สำหรับ forward pass บน CPU 1 thread | [metrics.json](tsl51_plain_lstm_bundle/metrics.json) |

เมื่อเปิดเดโมด้วยค่าตั้งต้น เดโมอ่าน metadata ใน `webcam_demo/model` ซึ่งระบุ 48 เฟรมและ threshold `0.0` ชุดค่าที่ใช้ประเมินในตารางคือ 30 เฟรมและ threshold `0.15` จาก bundle นี้ [metadata ของเดโม](../webcam_demo/model/metadata.json)

**เมื่อเทรนโมเดลใหม่** ให้อัปเดตสรุปและลิงก์ในหัวข้อนี้จาก `metadata.json`, `metrics.json`, `ablation.csv` และไฟล์ history ของโหมดที่เลือก เพิ่มวันที่เทรนหรือ Run ID หากมีบันทึก [Notebook Plain LSTM](../train_colab/train_tsl51_plain_lstm_colab.ipynb)

## ไฟล์ใน `tsl51_plain_lstm_bundle`

### โมเดล โค้ด และผลการประเมิน

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| [model.torchscript.pt](tsl51_plain_lstm_bundle/model.torchscript.pt) | โมเดล Plain LSTM สำหรับ inference รับเทนเซอร์ `[batch, 30, 216]` และคืน logits ที่ปรับด้วย temperature ขนาด `[batch, 52]` |
| [best_weights.pt](tsl51_plain_lstm_bundle/best_weights.pt) | น้ำหนัก PyTorch (`state_dict`) ของโหมด `geometry_motion` ที่เลือกจาก epoch 7 |
| [metadata.json](tsl51_plain_lstm_bundle/metadata.json) | ระบุชุดข้อมูล revision การตั้งค่าเทรน สถาปัตยกรรม ลำดับพิกัด รายชื่อคลาส ค่า temperature และ confidence threshold |
| [metrics.json](tsl51_plain_lstm_bundle/metrics.json) | สรุปโหมดและ epoch ที่เลือก ขนาดชุดข้อมูล คะแนนทดสอบแบบ argmax และแบบใช้ threshold ผล calibration และเวลา forward pass บน CPU |
| [tsl_preprocess.py](tsl51_plain_lstm_bundle/tsl_preprocess.py) | อ่าน landmark จาก CSV หรืออาร์เรย์ จัดลำดับ 54 จุด ปรับพิกัดและกระจายเฟรมตามเวลาให้ได้ `float32` ขนาด `30 × 216` สำหรับโมเดลนี้ |
| [tsl_inference.py](tsl51_plain_lstm_bundle/tsl_inference.py) | `SignPredictor` โหลดโมเดลบน CPU รับ CSV หรืออาร์เรย์ landmark แล้วคืนรหัสท่า ชื่อภาษาไทย และความมั่นใจตาม threshold ใน metadata |
| [splits.csv](tsl51_plain_lstm_bundle/splits.csv) | รายการคลิปสำหรับ `train`, `val`, `calib` และ `test` พร้อมแหล่งข้อมูล รหัสท่า กลุ่มคลิปต้นฉบับ และเหตุผลที่คัดออกหากมี |

### ประวัติการเทรนและผลทดสอบ

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| [ablation.csv](tsl51_plain_lstm_bundle/ablation.csv) | เปรียบเทียบ 3 โหมดฟีเจอร์ด้วยจำนวนฟีเจอร์ จำนวนพารามิเตอร์ best epoch คะแนน expert validation และ user calibration รวมถึงเวลาเทรน |
| [coordinates_history.csv](tsl51_plain_lstm_bundle/coordinates_history.csv) | Loss, accuracy, validation macro-F1 และ learning rate ราย epoch ของโหมดพิกัดพื้นฐาน `coordinates` |
| [geometry_history.csv](tsl51_plain_lstm_bundle/geometry_history.csv) | ประวัติราย epoch ของโหมด `geometry` ที่เพิ่มฟีเจอร์เรขาคณิต |
| [geometry_motion_history.csv](tsl51_plain_lstm_bundle/geometry_motion_history.csv) | ประวัติราย epoch ของโหมด `geometry_motion` ที่เพิ่มฟีเจอร์การเคลื่อนไหวและถูกเลือกสำหรับ export |
| [tsl51_user_confusion.csv](tsl51_plain_lstm_bundle/tsl51_user_confusion.csv) | ตารางจำนวนคลิปของ `tsl51_user` แถวคือคลาสจริง คอลัมน์คือคลาสที่ทำนายหลังใช้ threshold |
| [tsl51_user_per_class.csv](tsl51_plain_lstm_bundle/tsl51_user_per_class.csv) | Precision, recall, F1 และจำนวนคลิปจริง (`support`) รายคลาส พร้อม `sign_id` และชื่อภาษาไทย |
| [tsl51_user_predictions.csv](tsl51_plain_lstm_bundle/tsl51_user_predictions.csv) | ผลรายคลิปพร้อมคลาสจริง ผล top-1 ผลหลังใช้ threshold ความมั่นใจ และสถานะว่าทำนายถูกหรือไม่ |
| [tsl51_user_confidence_bins.csv](tsl51_plain_lstm_bundle/tsl51_user_confidence_bins.csv) | จำนวนคลิป accuracy และค่าความมั่นใจเฉลี่ยในแต่ละช่วง ทั้งก่อนและหลังปรับด้วย temperature |
| [results.png](tsl51_plain_lstm_bundle/results.png) | กราฟ validation macro-F1 ราย epoch ของทั้ง 3 โหมด และกราฟความมั่นใจเทียบกับ accuracy ก่อนและหลัง calibration |