# โมเดลรู้จำภาษามือไทย TSL‑51

โครงการทดลอง **LSTM ทิศทางเดียว 1 ชั้น** กับฟีเจอร์ 4 แบบ เพื่อเปรียบเทียบว่าการเพิ่มข้อมูลรูปมือและการเคลื่อนไหวส่งผลต่อการจำแนกคำเดี่ยวอย่างไร โมเดลที่เว็บใช้เป็นค่าเริ่มต้นอยู่ใน `tsl51_finger_geometry_bundle` ใช้โหมด `geometry_motion_fingers` ส่วน `tsl51_plain_lstm_bundle` เก็บผลการทดลองสามโหมดแรกและโมเดลที่ส่งออกจากโหมด `geometry_motion` [โมเดลเริ่มต้นของเว็บ](../tsl_core/config.py) · [Notebook Plain LSTM](../train_colab/train_tsl51_plain_lstm_colab.ipynb) · [Notebook Finger Geometry](../train_colab/train_tsl51_finger_geometry_colab.ipynb)

## อินพุตและเอาต์พุตของโมเดล

ระบบรับข้อมูลจุดสำคัญ **54 จุดต่อเฟรม** จากมือซ้ายและขวาข้างละ 21 จุด ไหล่ ศอก และข้อมือรวม 6 จุด และใบหน้า 6 จุด จัดลำดับพิกัด `x, y, z` จากนั้นเลื่อนจุดอ้างอิงและปรับสเกลตามไหล่เมื่อมีข้อมูลเพียงพอ แล้วกระจายลำดับตามเวลาให้เท่ากันที่ **30 เฟรมต่อคลิป** แต่ละเฟรมมีพิกัด 162 ค่าและตัวบอกว่าพบจุดหรือไม่ 54 ค่า รวม **216 ค่า** จุดที่ขาดจะใช้ศูนย์ควบคู่กับตัวบอกสถานะ เพื่อให้แยกจากจุดที่ตรวจพบได้ [โค้ดเตรียมข้อมูล](../tsl_core/preprocess.py)

อินพุตภายนอกของโมเดลที่ส่งออกทั้งสองชุดจึงมีขนาด `[batch, 30, 216]` การสร้างฟีเจอร์เพิ่มเกิดในโมเดลก่อนเข้า LSTM ซึ่งอ่านเฟรมตามลำดับ แล้วส่งสถานะสุดท้ายผ่านชั้นเชิงเส้นเพื่อจำแนก **52 คลาส** (51 รูปท่าและ `null_act`) ไฟล์ TorchScript คืน logits ที่หารด้วย temperature แล้ว ขนาด `[batch, 52]` ตัวทำนายจึงใช้ softmax เพื่อหาความน่าจะเป็นรายคลาส [Metadata Plain LSTM](tsl51_plain_lstm_bundle/metadata.json) · [Metadata Finger Geometry](tsl51_finger_geometry_bundle/metadata.json) · [โค้ดทำนาย](../tsl_core/inference.py)

## ความแตกต่างของฟีเจอร์ทั้ง 4 แบบ

| โหมด | สิ่งที่ LSTM ใช้ต่อเฟรม | ฟีเจอร์ต่อเฟรม | พารามิเตอร์ |
| --- | --- | ---: | ---: |
| `coordinates` | ใช้พิกัดที่ปรับแล้วและตัวบอกสถานะจุดเป็นข้อมูลพื้นฐาน ให้ LSTM เรียนรู้ความสัมพันธ์ของตำแหน่งและลำดับท่าจากพิกัด | 216 | 183,860 |
| `geometry` | เพิ่ม **156 ค่า** จาก `coordinates` ได้แก่ พิกัดมือเทียบข้อมือและปรับตามขนาดฝ่ามือ 126 ค่า ค่าโคไซน์มุมข้อนิ้ว 20 ค่า มุมศอก 2 ค่า และระยะระหว่างคู่จุดบนภาพ 8 ค่า เช่น ระยะระหว่างข้อมือทั้งสองข้าง | 372 | 263,732 |
| `geometry_motion` | เพิ่ม **36 ค่า** จาก `geometry` ได้แก่ การเปลี่ยนตำแหน่งแนว `x` และ `y` ของข้อมือและปลายนิ้ว 12 จุดระหว่างเฟรมติดกัน รวม 24 ค่า พร้อมตัวบอกว่าใช้ผลต่างได้อีก 12 ค่า เพื่อให้ข้อมูลการเคลื่อนไหวโดยตรง | 408 | 282,164 |
| `geometry_motion_fingers` | เพิ่ม **76 ค่า** จาก `geometry_motion` หรือ 38 ค่าต่อมือ ประกอบด้วยความเหยียดของนิ้ว ทิศจากโคนนิ้วไปปลายนิ้วตามแกนอ้างอิงของฝ่ามือ มุมที่โคนนิ้ว ระยะจากปลายนิ้วโป้งไปยังปลายนิ้วอีกสี่นิ้ว และตัวบอกว่าฟีเจอร์นั้นคำนวณได้หรือไม่ | 484 | 321,076 |

ทุกโหมดอ่านลำดับ 30 เฟรมผ่าน LSTM เหมือนกัน โหมด `geometry` เพิ่มข้อมูลรูปทรงในเฟรมเดียว โหมด `geometry_motion` เพิ่มผลต่างระหว่างเฟรม และโหมด `geometry_motion_fingers` เพิ่มการวัดรายละเอียดรูปนิ้วในเฟรมเดียวควบคู่กับผลต่างที่มีอยู่ จำนวนพารามิเตอร์เพิ่มขึ้นตามจำนวนอินพุตที่เชื่อมเข้า LSTM ขณะที่ขนาด hidden state คงที่ที่ 128 [โค้ดสร้างฟีเจอร์ทั้งสี่แบบ](../train_colab/train_tsl51_finger_geometry_colab.ipynb) · [จำนวนฟีเจอร์และพารามิเตอร์ชุด Plain LSTM](tsl51_plain_lstm_bundle/ablation.csv) · [จำนวนฟีเจอร์และพารามิเตอร์ชุด Finger Geometry](tsl51_finger_geometry_bundle/ablation.csv)

## วิธีฝึกและเลือกโมเดล

ทั้งสองชุดใช้การแบ่งคลิปเดียวกันจาก `Namonpas/thai-sign-language-tsl51` ที่ revision `6d3dde16db90e5cc10c6fd5e8a36e3be18a68df5` ชุดผู้เชี่ยวชาญแบ่งตามกลุ่มคลิปต้นฉบับภายในแต่ละคลาส โดยกันประมาณ 20% ของกลุ่มไว้ตรวจสอบ ชุด `val` ใช้คลิปต้นฉบับ ส่วน `train` ใช้คลิปต้นฉบับและคลิปดัดแปลงได้สูงสุด 8 คลิปต่อคลิปต้นฉบับ ชุดผลที่เก็บไว้ใช้ข้อมูลผู้เชี่ยวชาญจากชุดหลักตาม metadata [รายการแบ่งคลิป](tsl51_finger_geometry_bundle/splits.csv) · [Metadata และการตั้งค่า](tsl51_finger_geometry_bundle/metadata.json) · [ชุดข้อมูล TSL‑51](https://huggingface.co/datasets/Namonpas/thai-sign-language-tsl51/blob/main/README.md)

| ชุดข้อมูล | จำนวนคลิป | ใช้ทำอะไร |
| --- | ---: | --- |
| `train` | 7,479 | อัปเดตน้ำหนักของแต่ละโหมดจากคลิปผู้เชี่ยวชาญ |
| `val` | 201 | ตรวจผลจากคลิปผู้เชี่ยวชาญระหว่างฝึก และเลือก epoch ที่ให้ Macro-F1 สูงสุดของแต่ละโหมด |
| `calib` | 156 | เปรียบเทียบโหมดบนคลิปผู้ใช้เพื่อเลือกว่าจะส่งออกโหมดใด และใช้ปรับความมั่นใจกับเกณฑ์คัดผล |
| `test` | 391 | ประเมินกับคลิปผู้ใช้หลังจากเลือกโหมดและปรับค่าแล้ว |

1. **ฝึกแต่ละโหมดแยกกัน** ด้วย `SignLSTM` และ seed 42 โหมดที่เพิ่มฟีเจอร์จะเปลี่ยนขนาดอินพุต LSTM ส่วนค่าฝึกร่วมคือ LSTM หนึ่งชั้น hidden size 128, dropout 0.25 ก่อนชั้นจำแนก, batch size 64 และ Adam ที่ learning rate เริ่มต้น 0.001 ใช้ weighted cross-entropy โดยให้น้ำหนักคลาสตามส่วนกลับของรากที่สองของจำนวนตัวอย่างในชุดฝึกแล้วปรับค่าเฉลี่ยของน้ำหนักให้เป็น 1
2. **เลือก checkpoint ของแต่ละโหมด** จาก Macro-F1 บน `val` หลังแต่ละ epoch ตัวปรับ learning rate จะติดตามค่าเดียวกันและลด learning rate ลงครึ่งหนึ่งเมื่อเข้าเงื่อนไขของ `ReduceLROnPlateau` จำกัดการฝึกสูงสุด 50 epochs และหยุดเมื่อ Macro-F1 บน `val` ไม่ดีขึ้นต่อเนื่อง 8 epochs
3. **เลือกโหมดที่จะส่งออก** โดยนำ checkpoint ของแต่ละโหมดมาทำนายแบบ top-1 บน `calib` เลือกจาก Macro-F1 สูงสุด หากเท่ากันจึงใช้ accuracy แล้วพิจารณาจำนวนพารามิเตอร์ที่น้อยกว่า
4. **ปรับค่าการทำนาย** บน `calib` โดยหา temperature ที่ทำให้ log loss ต่ำที่สุด จากนั้นหาเกณฑ์ความมั่นใจที่ให้ Macro-F1 สูงสุดเมื่อจัดผล top-1 ที่ต่ำกว่าเกณฑ์เป็น `null_act` แล้วจึงใช้ค่าที่เลือกประเมินบน `test` และส่งออกโมเดลพร้อม metadata [ขั้นตอนฝึก Plain LSTM](../train_colab/train_tsl51_plain_lstm_colab.ipynb) · [ขั้นตอนฝึก Finger Geometry](../train_colab/train_tsl51_finger_geometry_colab.ipynb)

ค่าเริ่มต้นของ **Notebook Plain LSTM** ทดลอง `coordinates`, `geometry` และ `geometry_motion` และได้ `geometry_motion` สำหรับส่งออก ส่วน **Notebook Finger Geometry** ทดลอง `geometry_motion` อีกครั้งเป็นตัวอ้างอิงและเพิ่ม `geometry_motion_fingers` ซึ่งได้เลือกสำหรับส่งออก โน้ตบุ๊ก Finger Geometry รองรับทั้งสี่โหมดผ่าน `FEATURE_MODES` หากต้องการฝึกครบในการรันเดียว ให้ตั้งเป็น `("coordinates", "geometry", "geometry_motion", "geometry_motion_fingers")` ก่อนรันใน Google Colab [Notebook Plain LSTM](../train_colab/train_tsl51_plain_lstm_colab.ipynb) · [Notebook Finger Geometry](../train_colab/train_tsl51_finger_geometry_colab.ipynb)

## ผลเปรียบเทียบทั้ง 4 แบบ

| โหมด | Epoch ที่เลือก / ฝึกทั้งหมด | Accuracy ชุด `val` | Macro-F1 ชุด `val` | Accuracy ชุด `calib` | Macro-F1 ชุด `calib` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `coordinates` | 23 / 31 | 99.00% | 99.07% | 39.74% | 32.24% |
| `geometry` | 6 / 14 | 99.00% | 99.02% | 51.28% | 49.04% |
| `geometry_motion` | 7 / 15 | 100.00% | 100.00% | 48.72% | 49.37% |
| `geometry_motion_fingers` | 7 / 15 | 99.00% | 99.02% | **57.05%** | **53.66%** |

ตัวเลขในตารางมาจากการเลือกคลาสอันดับหนึ่ง (top-1) `geometry` มี accuracy บน `calib` สูงกว่า `geometry_motion` เล็กน้อย ส่วน `geometry_motion` มี Macro-F1 สูงกว่าและจึงถูกเลือกในการทดลอง Plain LSTM ค่า Macro-F1 ให้น้ำหนักแต่ละคลาสเท่ากัน ส่วน accuracy วัดสัดส่วนคลิปที่ทายถูก ในการทดลอง Finger Geometry โหมด `geometry_motion_fingers` ให้ทั้งสองค่าสูงสุดบน `calib` [ผลสามโหมดแรก](tsl51_plain_lstm_bundle/ablation.csv) · [ผลทดลองเพิ่มฟีเจอร์นิ้ว](tsl51_finger_geometry_bundle/ablation.csv)

### ผลชุดทดสอบผู้ใช้ของสองโมเดลที่ส่งออก

| โหมด | Accuracy top-1 | Macro-F1 top-1 | เกณฑ์คัดผล top-1 | Accuracy หลังใช้เกณฑ์ | Macro-F1 หลังใช้เกณฑ์ |
| --- | ---: | ---: | ---: | ---: | ---: |
| `geometry_motion` | 54.48% | 53.86% | 0.15 | 53.20% | 52.84% |
| `geometry_motion_fingers` | 57.54% | 55.60% | 0.23 | 56.78% | 56.12% |

ไฟล์ที่ส่งออกมีผล `test` สำหรับสองโหมดในตาราง ส่วน `coordinates` และ `geometry` มีผล `val` และ `calib` ในรายงานที่เก็บไว้ ชุด `test` เป็นคลิปคำเดี่ยวของผู้ทำท่าคนเดียว 391 คลิป จึงใช้เปรียบเทียบโมเดลในชุดนี้ เวลามัธยฐานเฉพาะ forward pass บน CPU หนึ่งเธรดคือ 1.38 ms สำหรับ `geometry_motion` และ 1.95 ms สำหรับ `geometry_motion_fingers` [ผล Plain LSTM](tsl51_plain_lstm_bundle/metrics.json) · [ผล Finger Geometry](tsl51_finger_geometry_bundle/metrics.json) · [ผล top-1 บนชุดทดสอบเดียวกัน](tsl51_finger_geometry_bundle/finger_geometry_comparison.csv)

เกณฑ์ในตารางใช้พิจารณาความมั่นใจของคลาสอันดับหนึ่ง ส่วนเว็บเรียนดูค่าความน่าจะเป็นของ **คลาสเป้าหมายที่กำหนดไว้สำหรับคำบนจอ** และบันทึกผ่านเมื่อถึง **50%** [การให้คะแนนของเว็บ](../backend/ai_model.py) · [เกณฑ์ผ่าน](../backend/curriculum.py)

## ไฟล์สำคัญในชุดโมเดล

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| `model.torchscript.pt` และ `best_weights.pt` | โมเดลพร้อมทำนายและน้ำหนัก PyTorch ของ checkpoint ที่ได้รับเลือก [Plain LSTM](tsl51_plain_lstm_bundle/model.torchscript.pt) · [Finger Geometry](tsl51_finger_geometry_bundle/model.torchscript.pt) |
| `metadata.json` และ `metrics.json` | รายการคลาส ขนาดอินพุต การตั้งค่าฝึก ค่า temperature เกณฑ์ความมั่นใจ และผลประเมิน [Metadata Plain LSTM](tsl51_plain_lstm_bundle/metadata.json) · [Metrics Plain LSTM](tsl51_plain_lstm_bundle/metrics.json) · [Metadata Finger Geometry](tsl51_finger_geometry_bundle/metadata.json) · [Metrics Finger Geometry](tsl51_finger_geometry_bundle/metrics.json) |
| `ablation.csv` และ `*_history.csv` | ผลเปรียบเทียบโหมดและประวัติราย epoch [Coordinates](tsl51_plain_lstm_bundle/coordinates_history.csv) · [Geometry](tsl51_plain_lstm_bundle/geometry_history.csv) · [Geometry Motion](tsl51_plain_lstm_bundle/geometry_motion_history.csv) · [Finger Geometry](tsl51_finger_geometry_bundle/geometry_motion_fingers_history.csv) |
| `tsl51_user_predictions.csv`, `tsl51_user_per_class.csv` และ `tsl51_user_confusion.csv` | ผลทำนายรายคลิป คะแนนรายคลาส และตารางคลาสจริงเทียบกับคลาสที่ทำนายหลังใช้เกณฑ์ [ผลรายคลิป](tsl51_finger_geometry_bundle/tsl51_user_predictions.csv) · [ผลรายคลาส](tsl51_finger_geometry_bundle/tsl51_user_per_class.csv) · [ตารางความสับสน](tsl51_finger_geometry_bundle/tsl51_user_confusion.csv) |
| `results.png` และ `tsl51_user_confidence_bins.csv` | กราฟการฝึกและสถิติความมั่นใจก่อนและหลังปรับด้วย temperature [กราฟ Plain LSTM](tsl51_plain_lstm_bundle/results.png) · [กราฟ Finger Geometry](tsl51_finger_geometry_bundle/results.png) · [สถิติความมั่นใจ](tsl51_finger_geometry_bundle/tsl51_user_confidence_bins.csv) |
| `tsl_preprocess.py` และ `tsl_inference.py` | ตัวอย่างโปรแกรมเตรียมจุดและโหลดโมเดลในชุดส่งออก [การเตรียมข้อมูล](tsl51_finger_geometry_bundle/tsl_preprocess.py) · [การทำนาย](tsl51_finger_geometry_bundle/tsl_inference.py) |

เว็บหลัก เว็บทดสอบ API และเดโมบนคอมใช้ `tsl51_finger_geometry_bundle` เป็นค่าเริ่มต้น สามารถเลือกชุด Plain LSTM ด้วย `--model-dir` โดยให้พาธชี้ไปที่ `bundle/tsl51_plain_lstm_bundle` โฟลเดอร์ `webcam_demo/model` เป็นชุดเดโมรุ่นก่อนที่ใช้ metadata สำหรับ 48 เฟรมและเกณฑ์ 0.0 [การตั้งค่าโมเดลเริ่มต้น](../tsl_core/config.py) · [Metadata เดโมรุ่นก่อน](../webcam_demo/model/metadata.json)
