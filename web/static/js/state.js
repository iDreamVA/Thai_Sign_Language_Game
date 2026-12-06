/* ข้อมูลคำศัพท์และความคืบหน้าของผู้เรียน (ซิงก์กับ ProgressTracker ฝั่ง Backend) */

class Vocabulary {
  #categories = [];
  #ready = false;
  #passScore = 0.5;

  get ready() { return this.#ready; }
  get categories() { return this.#categories; }
  get passScore() { return this.#passScore; }

  load(data) {
    this.#categories = data.categories;
    this.#passScore = data.passScore || this.#passScore;
    this.#ready = true;
  }

  find(id) {
    return this.#categories.find((category) => category.id === String(id) || category.categoryId === Number(id));
  }

  next(id) {
    const index = this.#categories.findIndex((category) => category.id === String(id) || category.categoryId === Number(id));
    return this.#categories[index + 1] || null;
  }

  totalWords() {
    return this.#categories.reduce((total, category) => total + category.words.length, 0);
  }
}

class LearningProgress {
  #key = 'tsl-progress-v2';
  #data = { learned: {}, quiz: {} };

  constructor() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(this.#key)); } catch {}
    if (saved) this.#data = { learned: {}, quiz: {}, ...saved };
  }

  #save() {
    localStorage.setItem(this.#key, JSON.stringify(this.#data));
  }

  // ซิงก์สถานะความคืบหน้าจาก ProgressTracker (IP-based)
  syncFromBackend(categories) {
    for (const cat of categories) {
      if (!cat.progress) continue;
      const { learnedCount, quizzedCount, totalWords, isCompleted } = cat.progress;

      // รายการคำที่เรียนแล้วตาม wordId ที่ backend บันทึกไว้ (backend เป็นตัวจริง)
      // ไม่เดาจากจำนวน เพราะถ้าเรียนข้ามลำดับ การตัด N คำแรกจะติดเครื่องหมายผิดคำ
      if (Array.isArray(cat.progress.learnedWordIds)) {
        const ids = new Set(cat.progress.learnedWordIds);
        this.#data.learned[cat.id] = cat.words.filter((w) => ids.has(w.wordId)).map((w) => w.word);
      } else if (learnedCount === 0) {
        this.#data.learned[cat.id] = [];
      }

      // อัปเดตสถานะการสอบของหมวด
      if (quizzedCount > 0 || isCompleted) {
        const score = totalWords > 0 ? quizzedCount / totalWords : 0;
        const prev = this.#data.quiz[cat.id];
        this.#data.quiz[cat.id] = {
          last: Math.max(score, prev?.last || 0),
          correct: Math.max(quizzedCount, prev?.correct || 0),
          total: totalWords,
          passed: Boolean(isCompleted || prev?.passed),
        };
      }
    }
    this.#save();
  }

  replace({ learned, quiz }) {
    this.#data = { learned, quiz };
    this.#save();
  }

  clear() { this.replace({ learned: {}, quiz: {} }); }

  markLearned(categoryId, word) {
    const id = String(categoryId);
    const list = this.#data.learned[id] || (this.#data.learned[id] = []);
    if (!list.includes(word)) {
      list.push(word);
      this.#save();
    }
  }

  isLearned(categoryId, word) {
    return (this.#data.learned[String(categoryId)] || []).includes(word);
  }

  learnedCount(category) {
    return category.words.filter((item) => this.isLearned(category.id, item.word)).length;
  }

  firstUnlearned(category) {
    const index = category.words.findIndex((item) => !this.isLearned(category.id, item.word));
    return index < 0 ? 0 : index;
  }

  quizOf(category) { return this.#data.quiz[String(category.id)] || null; }

  quizState(category) {
    const quiz = this.quizOf(category);
    if (!quiz) return 'todo';
    return quiz.passed ? 'pass' : 'fail';
  }

  recordQuiz(category, correct, total, passScore) {
    const id = String(category.id);
    const score = correct / total;
    const passed = score >= passScore;
    const previous = this.quizOf(category);
    if (!(previous?.passed && score < previous.last)) {
      this.#data.quiz[id] = { last: score, correct, total, passed: Boolean(previous?.passed || passed) };
    }
    this.#save();
    return { score, passed };
  }
}

export const vocabulary = new Vocabulary();
export const progress = new LearningProgress();

export class QuizAttempt {
  #words;
  #answers = [];
  #index = 0;

  constructor(words) { this.#words = [...words]; }

  get total() { return this.#words.length; }
  get index() { return this.#index; }
  get word() { return this.#words[this.#index]; }
  get correct() { return this.#answers.filter(Boolean).length; }
  get locked() { return this.#index >= this.total || this.#index in this.#answers; }

  isCorrect(index) { return this.#answers[index] === true; }

  answer(correct) {
    if (this.locked) return false;
    this.#answers[this.#index] = correct;
    return true;
  }

  advance() {
    if (this.#index in this.#answers) this.#index += 1;
    return this.#index < this.total;
  }
}
