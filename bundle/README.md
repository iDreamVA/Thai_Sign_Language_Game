## `tsl51_lstm_bundle`

โฟลเดอร์นี้เก็บ **BiLSTM 2 ชั้น** รุ่นเดิม ใช้ 48 เฟรม × 216 ฟีเจอร์ต่อคลิป มี hidden size 128 ต่อทิศทาง และจำแนก 52 คลาส [Notebook BiLSTM](../train_colab/train_tsl51_bi_lstm_colab.ipynb)

| รายการ | ผลของ BiLSTM | แหล่งข้อมูล |
| --- | --- | --- |
| ค่าตั้งต้นการเทรน | Seed `42` · batch size `128` · learning rate เริ่มต้น `0.001` · สูงสุด 50 epochs · patience 9 epochs · validation fraction `0.20` | [metadata.json](tsl51_lstm_bundle/metadata.json) |
| Checkpoint ที่เลือก | Epoch **11** จากประวัติ 20 epochs · threshold `0.0` | [metrics.json](tsl51_lstm_bundle/metrics.json), [history.csv](tsl51_lstm_bundle/history.csv) |
| Validation | Accuracy **99.50%** · macro-F1 **0.9951** · 201 คลิป | [metrics.json](tsl51_lstm_bundle/metrics.json) |
| Test `tsl51_user` | Accuracy **53.75%** · macro-F1 **0.4949** · 547 คลิป | [metrics.json](tsl51_lstm_bundle/metrics.json) |

### โมเดล โค้ด ข้อมูล และไฟล์ ZIP

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| [model.torchscript.pt](tsl51_lstm_bundle/model.torchscript.pt) | โมเดล BiLSTM แบบ TorchScript สำหรับ inference รับ `48 × 216` ต่อคลิปและให้ logits 52 คลาส |
| [best_weights.pt](tsl51_lstm_bundle/best_weights.pt) | น้ำหนัก PyTorch ของ checkpoint ที่เลือกใน epoch 11 |
| [metadata.json](tsl51_lstm_bundle/metadata.json) | ค่าตั้งต้นการเทรน ขนาดอินพุต ลำดับฟีเจอร์ รายชื่อคลาส และ threshold |
| [metrics.json](tsl51_lstm_bundle/metrics.json) | สรุป Accuracy และ macro-F1 ของ validation และ `tsl51_user` |
| [history.csv](tsl51_lstm_bundle/history.csv) | Training loss, validation accuracy, validation macro-F1, learning rate และเวลาราย epoch |
| [splits.csv](tsl51_lstm_bundle/splits.csv) | รายการคลิปแยกตาม split พร้อมข้อมูลแหล่งที่มา คลาส และกลุ่มคลิป |
| [tsl51_user_confusion.csv](tsl51_lstm_bundle/tsl51_user_confusion.csv) | Confusion matrix แบบจำนวนคลิปของชุดทดสอบ |
| [tsl51_user_per_class.csv](tsl51_lstm_bundle/tsl51_user_per_class.csv) | Precision, recall, F1 และ support รายคลาสพร้อมชื่อภาษาไทย |
| [tsl_preprocess.py](tsl51_lstm_bundle/tsl_preprocess.py) | อ่านพิกัด landmark และแปลงเป็นฟีเจอร์ขนาด `48 × 216` ตามลำดับที่โมเดลใช้ |
| [tsl_inference.py](tsl51_lstm_bundle/tsl_inference.py) | `SignPredictor` สำหรับโหลดโมเดลบน CPU และทำนายจาก CSV หรืออาร์เรย์ landmark |
| [model_plots.zip](tsl51_lstm_bundle/model_plots.zip) | รวม learning curves, training efficiency และรายงานชุดทดสอบในรูป PNG, PDF และ CSV |
| [model_graphs_thai.zip](tsl51_lstm_bundle/model_graphs_thai.zip) | รวมกราฟ loss/accuracy และ confusion matrix แบบจำนวนคลิปกับแบบสัดส่วน ในรูป PNG และ PDF |

### กราฟการเทรนใน `plots/`

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| **learning_curves** · [PNG](tsl51_lstm_bundle/plots/learning_curves.png) · [PDF](tsl51_lstm_bundle/plots/learning_curves.pdf) · [PDF ชื่อ learning_curves_zu1md1s8](tsl51_lstm_bundle/plots/learning_curves_zu1md1s8.pdf) | กราฟตัวชี้วัดราย epoch รวม validation accuracy และ validation macro-F1 |
| **training_efficiency** · [PNG](tsl51_lstm_bundle/plots/training_efficiency.png) · [PDF](tsl51_lstm_bundle/plots/training_efficiency.pdf) | กราฟ training loss, learning rate และเวลาต่อ epoch |
| **training_validation_loss_accuracy** · [PNG](tsl51_lstm_bundle/plots/training_validation_loss_accuracy.png) · [PDF](tsl51_lstm_bundle/plots/training_validation_loss_accuracy.pdf) | กราฟ Loss และ Accuracy ต่อ epoch สำหรับดู training loss และ validation accuracy |

### ผลทดสอบใน `plots/tsl51_user/`

| ไฟล์ | ข้อมูลและการใช้งาน |
| --- | --- |
| [class_mapping.csv](tsl51_lstm_bundle/plots/tsl51_user/class_mapping.csv) | ตารางรหัส `C00`–`C51` พร้อม `sign_id` และชื่อภาษาไทย |
| [per_class.csv](tsl51_lstm_bundle/plots/tsl51_user/per_class.csv) | ตาราง support, precision, recall และ F1 ตามรหัสคลาสในกราฟ |
| [summary_metrics.csv](tsl51_lstm_bundle/plots/tsl51_user/summary_metrics.csv) | ตัวชี้วัดรวม Accuracy, precision/recall/F1 แบบ macro, weighted และ micro, MCC และ Cohen’s kappa |
| **summary_metrics** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/summary_metrics.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/summary_metrics.pdf) · [PDF ชื่อ summary_metrics_32hanufw](tsl51_lstm_bundle/plots/tsl51_user/summary_metrics_32hanufw.pdf) | กราฟสรุป Accuracy และคะแนน precision, recall, F1 ของชุดทดสอบ |
| **agreement_metrics** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/agreement_metrics.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/agreement_metrics.pdf) · [PDF ชื่อ agreement_metrics_6wxacejr](tsl51_lstm_bundle/plots/tsl51_user/agreement_metrics_6wxacejr.pdf) | กราฟ MCC และ Cohen’s kappa |
| **confusion_counts** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/confusion_counts.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/confusion_counts.pdf) · [PDF ชื่อ confusion_counts_uyfb3fc_](tsl51_lstm_bundle/plots/tsl51_user/confusion_counts_uyfb3fc_.pdf) | Heatmap จำนวนคลิปตามคู่คลาสจริงและคลาสที่ทำนาย |
| **confusion_row_normalized** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/confusion_row_normalized.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/confusion_row_normalized.pdf) · [PDF ชื่อ confusion_row_normalized_pouefhrj](tsl51_lstm_bundle/plots/tsl51_user/confusion_row_normalized_pouefhrj.pdf) | Heatmap สัดส่วนการทำนายต่อคลาสจริง |
| **error_pairs** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/error_pairs.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/error_pairs.pdf) · [PDF ชื่อ error_pairs_tdwjw55w](tsl51_lstm_bundle/plots/tsl51_user/error_pairs_tdwjw55w.pdf) | กราฟ 20 คู่คลาสที่ทำนายสลับบ่อยที่สุด |
| **per_class_00** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/per_class_00.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/per_class_00.pdf) | กราฟ precision, recall, F1 และ support ของคลาส `C00`–`C19` |
| **per_class_20** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/per_class_20.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/per_class_20.pdf) · [PDF ชื่อ per_class_20_z47etce5](tsl51_lstm_bundle/plots/tsl51_user/per_class_20_z47etce5.pdf) | กราฟ precision, recall, F1 และ support ของคลาส `C20`–`C39` |
| **per_class_40** · [PNG](tsl51_lstm_bundle/plots/tsl51_user/per_class_40.png) · [PDF](tsl51_lstm_bundle/plots/tsl51_user/per_class_40.pdf) · [PDF ชื่อ per_class_40_mec84irn](tsl51_lstm_bundle/plots/tsl51_user/per_class_40_mec84irn.pdf) | กราฟ precision, recall, F1 และ support ของคลาส `C40`–`C51` |
