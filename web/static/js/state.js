/* ข้อมูลคำศัพท์และความคืบหน้าของผู้เรียน */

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

  find(id) { return this.#categories.find((category) => category.id === id); }

  next(id) {
    const index = this.#categories.findIndex((category) => category.id === id);
    return this.#categories[index + 1] || null;
  }

  totalWords() {
    return this.#categories.reduce((total, category) => total + category.words.length, 0);
  }
}

class LearningProgress {
  #key = 'tsl-progress-v2';
  #data;

  constructor() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(this.#key)); } catch {}
    this.#data = { learned: {}, quiz: {}, ...saved };
  }

  #save() { localStorage.setItem(this.#key, JSON.stringify(this.#data)); }

  replace({ learned, quiz }) {
    this.#data = { learned, quiz };
    this.#save();
  }

  clear() { this.replace({ learned: {}, quiz: {} }); }

  markLearned(categoryId, word) {
    const list = this.#data.learned[categoryId] || (this.#data.learned[categoryId] = []);
    if (!list.includes(word)) {
      list.push(word);
      this.#save();
    }
  }

  isLearned(categoryId, word) {
    return (this.#data.learned[categoryId] || []).includes(word);
  }

  learnedCount(category) {
    return category.words.filter((item) => this.isLearned(category.id, item.word)).length;
  }

  firstUnlearned(category) {
    const index = category.words.findIndex((item) => !this.isLearned(category.id, item.word));
    return index < 0 ? 0 : index;
  }

  quizOf(category) { return this.#data.quiz[category.id] || null; }

  quizState(category) {
    const quiz = this.quizOf(category);
    if (!quiz) return 'todo';
    return quiz.passed ? 'pass' : 'fail';
  }

  recordQuiz(category, correct, total, passScore) {
    const score = correct / total;
    const passed = score >= passScore;
    const previous = this.quizOf(category);
    if (!(previous?.passed && score < previous.last)) {
      this.#data.quiz[category.id] = { last: score, correct, total, passed: Boolean(previous?.passed || passed) };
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
