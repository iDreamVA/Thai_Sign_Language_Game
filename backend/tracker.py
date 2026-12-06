import json
from pathlib import Path


class ProgressTracker:
    """คลาสจัดการบันทึกและตรวจสอบความคืบหน้ารายคำศัพท์แยกตาม IP Address"""
    def __init__(self, storage_path: str | Path = "progress.json"):
        self._storage_path = Path(storage_path)
        self._progress = self._load_data()

    def _load_data(self) -> dict[str, dict[str, list[int]]]:
        try:
            saved = self._storage_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}
        return json.loads(saved) if saved.strip() else {}

    def _save_word(self, ip_address: str, word_id: int, activity: str) -> None:
        progress = self._progress.get(ip_address, {"learned": [], "quizzed": []})
        if word_id in progress[activity]:
            return
        updated = {**progress, activity: [*progress[activity], word_id]}
        next_progress = {**self._progress, ip_address: updated}
        self._storage_path.write_text(json.dumps(next_progress, ensure_ascii=False, indent=2), encoding="utf-8")
        self._progress = next_progress

    def save_learned_word(self, ip_address: str, word_id: int) -> None:
        self._save_word(ip_address, word_id, "learned")

    def save_quizzed_word(self, ip_address: str, word_id: int) -> None:
        self._save_word(ip_address, word_id, "quizzed")

    def get_category_progress(self, ip_address: str, category) -> dict:
        progress = self._progress.get(ip_address, {"learned": [], "quizzed": []})
        word_ids = [w.word_id for w in category.get_words()]
        learned_count = sum(1 for wid in word_ids if wid in progress["learned"])
        quizzed_count = sum(1 for wid in word_ids if wid in progress["quizzed"])
        total = len(word_ids)

        return {
            "learnedWordIds": [wid for wid in word_ids if wid in progress["learned"]],
            "quizzedWordIds": [wid for wid in word_ids if wid in progress["quizzed"]],
            "learnedCount": learned_count,
            "quizzedCount": quizzed_count,
            "totalWords": total,
            "isCompleted": (quizzed_count == total and total > 0)
        }
