from pathlib import Path

from webcam_demo.sign_catalog import CATEGORIES


STATIC_DIR = Path(__file__).resolve().parents[1] / 'web' / 'static'
PASS_SCORE = 0.5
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


class SignWord:
    def __init__(self, word_id: int, word_name: str, target_percent: float = PASS_SCORE * 100):
        self.word_id = word_id
        self.word_name = word_name
        self.target_percent = target_percent

    def find_clip(self):
        for suffix in ('.mp4', '.webm', '.mov'):
            path = f'clips/{self.word_name}{suffix}'
            if (STATIC_DIR / path).is_file():
                return path
        return None

    def get_word_info(self):
        clip = self.find_clip()
        return {
            'wordId': self.word_id, 'wordName': self.word_name,
            'videoPath': f'/{clip}' if clip else None, 'targetPercent': self.target_percent,
        }

    def check_pass(self, received_percent):
        return received_percent >= self.target_percent


class Category:
    def __init__(self, category_id, key, name, words):
        self.category_id = category_id
        self.key = key
        self.name = name
        self.words = words

    def get_words(self):
        return self.words

    def get_word_by_index(self, index):
        return self.words[index] if 0 <= index < len(self.words) else None


class LessonManager:
    def __init__(self, model):
        self.categories = []
        word_id = 1
        for category_id, key in enumerate(CATEGORIES, start=1):
            words = []
            for item in model.groups[key]:
                word = item['thai']
                if model.targets[word] == item:
                    words.append(SignWord(word_id, word))
                # Retain existing progress IDs when a variant is hidden.
                word_id += 1
            if words:
                self.categories.append(Category(category_id, key, WEB_TITLES[key], words))

    def get_all_categories(self):
        return [
            {'categoryId': cat.category_id, 'name': cat.name, 'wordCount': len(cat.words)}
            for cat in self.categories
        ]

    def get_category_by_id(self, category_id):
        return next((cat for cat in self.categories if cat.category_id == category_id), None)

    def get_categories_with_progress(self, user_ip, tracker):
        return [
            {
                'categoryId': cat.category_id, 'name': cat.name,
                'words': [word.get_word_info() for word in cat.words],
                'progress': tracker.get_category_progress(user_ip, cat),
            }
            for cat in self.categories
        ]
