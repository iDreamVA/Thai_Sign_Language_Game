from typing import List, Dict, Optional
from .tracker import ProgressTracker


class SignWord:
    """คลาสเก็บข้อมูลคำศัพท์ภาษามือ 1 คำ และเกณฑ์การผ่าน"""
    def __init__(self, word_id: int, word_name: str, video_path: str, target_percent: float = 50.0):
        self.word_id: int = word_id
        self.word_name: str = word_name
        self.video_path: str = video_path
        self.target_percent: float = target_percent

    def get_word_info(self) -> Dict[str, any]:
        return {
            "wordId": self.word_id,
            "wordName": self.word_name,
            "videoPath": self.video_path,
            "targetPercent": self.target_percent
        }

    def check_pass(self, received_percent: float) -> bool:
        return received_percent >= self.target_percent


class Category:
    """คลาสเก็บข้อมูลหมวดหมู่และรายการคำศัพท์ภายในหมวด"""
    def __init__(self, category_id: int, name: str, words: List[SignWord]):
        self.category_id: int = category_id
        self.name: str = name
        self.words: List[SignWord] = words

    def get_words(self) -> List[SignWord]:
        return self.words

    def get_word_by_index(self, index: int) -> Optional[SignWord]:
        if 0 <= index < len(self.words):
            return self.words[index]
        return None


class LessonManager:
    """คลาสศูนย์กลางจัดการหมวดหมู่ทั้งหมด 10 หมวด (51 คำศัพท์)"""
    def __init__(self):
        self.categories: List[Category] = []
        self.load_categories()

    def load_categories(self) -> None:
        raw_data = [
            ("ทักทายและมารยาท", [
                "สวัสดี (วัยเดียวกันหรืออายุน้อยกว่า)", "สบายดี", "ขอบคุณ", "ขอโทษ (วัยเดียวกันหรืออายุน้อยกว่า)"
            ]),
            ("คำถามในบทสนทนา", [
                "ทำไม", "ที่ไหน", "อะไร"
            ]),
            ("แนะนำตัวและครอบครัว", [
                "ฉัน (ท่าที่ 1)", "ฉัน (ท่าที่ 2)", "คุณ", "ชื่อ", "น้อง", "พี่", "ยาย", "แฟน", "แม่", "แมว"
            ]),
            ("กิจกรรมในชีวิตประจำวัน", [
                "กิน", "ทำงาน", "เที่ยว", "เรียน", "ไป", "อยู่บ้าน"
            ]),
            ("ความรู้สึกและอาการทางกาย", [
                "ดี", "ชอบ", "ง่วง", "กลัว", "เหงา", "เหนื่อย", "ร้อน", "โกรธ"
            ]),
            ("สถานที่รอบตัว", [
                "กรุงเทพ", "ตลาด", "บ้าน", "โรงเรียน"
            ]),
            ("วันและเวลา", [
                "วันนี้", "พรุ่งนี้", "เช้า", "วันหยุด"
            ]),
            ("ชีวิตและความสัมพันธ์", [
                "เกิด", "แต่งงาน", "โสด", "ด้วยกัน"
            ]),
            ("อาหารในชีวิตประจำวัน", [
                "ข้าว", "ไข่", "ขนมปัง"
            ]),
            ("ภาษามือและการสื่อสาร", [
                "ภาษามือ", "หูหนวก", "ถาม", "เรียก", "อย่า"
            ])
        ]

        self.categories = []
        word_id_counter = 1

        for cat_idx, (cat_name, word_list) in enumerate(raw_data, start=1):
            sign_words = []
            for word_name in word_list:
                video_path = f"static/videos/cat{cat_idx}_word{word_id_counter}.mp4"
                sign_words.append(SignWord(word_id=word_id_counter, word_name=word_name, video_path=video_path))
                word_id_counter += 1

            self.categories.append(Category(category_id=cat_idx, name=cat_name, words=sign_words))

    def get_all_categories(self) -> List[Dict[str, any]]:
        return [
            {
                "categoryId": cat.category_id,
                "name": cat.name,
                "wordCount": len(cat.get_words())
            }
            for cat in self.categories
        ]

    def get_category_by_id(self, category_id: int) -> Optional[Category]:
        for cat in self.categories:
            if cat.category_id == category_id:
                return cat
        return None

    def get_categories_with_progress(self, user_ip: str, tracker: ProgressTracker) -> List[Dict[str, any]]:
        result = []
        for cat in self.categories:
            progress = tracker.get_category_progress(user_ip, cat)
            result.append({
                "categoryId": cat.category_id,
                "name": cat.name,
                "words": [w.get_word_info() for w in cat.get_words()],
                "progress": progress
            })
        return result