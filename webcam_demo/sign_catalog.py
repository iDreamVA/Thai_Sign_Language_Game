"""Themed Thai Sign Language practice vocabulary and variant references."""


CATEGORIES = {
    'greetings': ('Greetings and Courtesy', 'สวัสดี สบายดี ขอบคุณ ขอโทษ'),
    'questions': ('Basic Questions', 'ทำไม ที่ไหน อะไร'),
    'family': ('Introductions and Family', 'ฉัน คุณ ชื่อ น้อง พี่ ยาย แฟน แม่ แมว'),
    'daily': ('Daily Activities', 'กิน ทำงาน เที่ยว เรียน ไป อยู่บ้าน'),
    'feelings': ('Feelings and Physical States', 'ดี ชอบ ง่วง กลัว เหงา เหนื่อย ร้อน โกรธ'),
    'places': ('Places', 'กรุงเทพ ตลาด บ้าน โรงเรียน'),
    'time': ('Days and Time', 'วันนี้ พรุ่งนี้ เช้า วันหยุด'),
    'life': ('Life Events and Relationships', 'เกิด แต่งงาน โสด ด้วยกัน'),
    'food': ('Food', 'ข้าว ไข่ ขนมปัง'),
    'communication': ('Communication', 'ภาษามือ หูหนวก ถาม เรียก อย่า'),
}

# Notes use the TSL-51 data card and dictionary entries checked for this catalog.
MODEL_VARIANT_NOTES = {
    'ฉัน_var_1': 'วางมือที่อก ใช้สุภาพหรือในบริบททั่วไป',
    'ฉัน_var_2': 'ชี้ตัวเอง ใช้กับคนสนิท',
    'สวัสดี_อายุเท่ากันหรือน้อยกว่า': 'ใช้กับคนวัยเดียวกันหรืออายุน้อยกว่า',
    'ขอโทษ_อายุเท่ากันหรือน้อยกว่า': 'ลูบฝ่ามือ ใช้กับคนวัยเดียวกันหรืออายุน้อยกว่า',
    'สบายดี_var_1': 'รูปทั่วไป',
    'ขอบคุณ_เปิดมือสองข้าง': 'รูปทั่วไปแบบเปิดมือสองข้าง',
    'ร้อน_สองมือ': 'ใช้สองมือ · ท่าที่ 1 https://www.th-sl.com/7399/',
    'ถาม_ทำท่ามือถามไปยังผู้นั้น': 'ทำท่าไปทางผู้ที่ถูกถาม',
    'ไป_var_2': ('คลิปพจนานุกรมที่รอเทียบกับ sign_id · ท่าที่ 1 https://www.th-sl.com/29131/ '
                 '· ท่าที่ 2 https://www.th-sl.com/23813/ · ท่าที่ 3 https://www.th-sl.com/19224/'),
    'ไข่_var_2': ('คลิปพจนานุกรมที่รอเทียบกับ sign_id · ท่าที่ 1 https://www.th-sl.com/29237/ '
                  '· ท่าที่ 2 https://www.th-sl.com/42406/'),
    'หูหนวก_var_2': ('คลิปพจนานุกรมที่รอเทียบกับ sign_id · https://www.th-sl.com/17695/ '
                    '· ท่าที่ 1 https://www.th-sl.com/20090/'),
}


class SignCatalog:
    def __init__(self, metadata):
        self._metadata = metadata

    @property
    def classes(self):
        return self._metadata['classes']

    def grouped_classes(self):
        by_word = {}
        for item in self.classes:
            if item['index'] != self._metadata['null_index']:
                by_word.setdefault(item['thai'], []).append(item)
        return {
            category: [item for word in words.split() for item in by_word.get(word, ())]
            for category, (_, words) in CATEGORIES.items()
        }

    def resolve_target(self, target):
        exact = [item for item in self.classes if item['sign_id'] == target]
        matches = exact or [item for item in self.classes if item['thai'] == target]
        if len(matches) != 1:
            options = ', '.join(item['sign_id'] for item in matches)
            raise ValueError(f'คำนี้มีหลายรูปท่า ให้ระบุ sign_id: {options}' if matches
                             else f'ไม่พบคำ {target!r} ใช้ --list-words เพื่อดูคำที่โมเดลรองรับ')
        return matches[0]
