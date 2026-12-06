import json
import os
from typing import List, Dict


class ProgressTracker:
    """คลาสจัดการบันทึกและตรวจสอบความคืบหน้ารายคำศัพท์แยกตาม IP Address"""
    def __init__(self, storage_path: str = "progress.json"):
        self.storage_path: str = storage_path
        self.progress_data: Dict[str, Dict[str, List[int]]] = self._load_data()

    def _load_data(self) -> Dict[str, Dict[str, List[int]]]:
        if os.path.exists(self.storage_path):
            with open(self.storage_path, "r", encoding="utf-8") as f:
                saved = f.read()
                return json.loads(saved) if saved.strip() else {}
        return {}

    def _save_to_file(self) -> None:
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(self.progress_data, f, ensure_ascii=False, indent=2)

    def _ensure_ip(self, ip_address: str) -> None:
        if ip_address not in self.progress_data:
            self.progress_data[ip_address] = {"learned": [], "quizzed": []}

    def save_learned_word(self, ip_address: str, word_id: int) -> None:
        self._ensure_ip(ip_address)
        if word_id not in self.progress_data[ip_address]["learned"]:
            self.progress_data[ip_address]["learned"].append(word_id)
            self._save_to_file()

    def save_quizzed_word(self, ip_address: str, word_id: int) -> None:
        self._ensure_ip(ip_address)
        if word_id not in self.progress_data[ip_address]["quizzed"]:
            self.progress_data[ip_address]["quizzed"].append(word_id)
            self._save_to_file()

    def get_category_progress(self, ip_address: str, category) -> Dict[str, any]:
        self._ensure_ip(ip_address)
        word_ids = [w.word_id for w in category.get_words()]
        learned_count = sum(1 for wid in word_ids if wid in self.progress_data[ip_address]["learned"])
        quizzed_count = sum(1 for wid in word_ids if wid in self.progress_data[ip_address]["quizzed"])
        total = len(word_ids)

        return {
            "learnedCount": learned_count,
            "quizzedCount": quizzed_count,
            "totalWords": total,
            "isCompleted": (quizzed_count == total and total > 0)
        }
