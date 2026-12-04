"""Model vocabulary and its Thai word categories."""


CATEGORIES = {
    'greetings': ('ทักทายและมารยาทพื้นฐาน', 'สวัสดี ขอบคุณ ขอโทษ สบายดี ไม่เป็นไร โชคดี'),
    'family': ('แนะนำตัวเองและครอบครัว', 'ชื่อ อายุ ฉัน คุณ แม่ พี่ น้อง แฟน ยาย'),
    'questions': ('คำถามพื้นฐาน', 'ทำไม อะไร ที่ไหน'),
    'daily': ('กิจกรรมในชีวิตประจำวัน', 'กิน ข้าว ไป ทำงาน เรียน อยู่บ้าน เที่ยว ถาม เรียก วันนี้ พรุ่งนี้'),
    'feelings': ('แสดงความรู้สึกต่อตัวเอง',
                 'รัก ชอบ ไม่ชอบ คิดถึง โกรธ เหงา กลัว เหนื่อย ง่วง เสียใจ เศร้า หิว อิ่ม ไม่สบาย เข้าใจ'),
    'other': ('อื่น ๆ', ''),
}


class SignCatalog:
    def __init__(self, metadata):
        self._metadata = metadata

    @property
    def classes(self):
        return self._metadata['classes']

    def grouped_classes(self):
        category_by_word = {
            word: category for category, (_, words) in CATEGORIES.items() for word in words.split()
        }
        groups = {category: [] for category in CATEGORIES}
        for item in self.classes:
            if item['index'] != self._metadata['null_index']:
                groups[category_by_word.get(item['thai'], 'other')].append(item)
        return groups

    def resolve_target(self, target):
        exact = [item for item in self.classes if item['sign_id'] == target]
        matches = exact or [item for item in self.classes if item['thai'] == target]
        if len(matches) != 1:
            options = ', '.join(item['sign_id'] for item in matches)
            raise ValueError(f'คำนี้มีหลายรูปท่า ให้ระบุ sign_id: {options}' if matches
                             else f'ไม่พบคำ {target!r} ใช้ --list-words เพื่อดูคำที่โมเดลรองรับ')
        return matches[0]
