/* ข้อมูลหมวดและคำ และความคืบหน้าของผู้ใช้ (เก็บใน localStorage) */
/* ================= ข้อมูลและความคืบหน้า ================= */
export let DATA = null;           // { categories:[{id,title,words:[{word,clip}]}], passScore }
export let PASS = 0.5;            // คะแนนที่ถือว่าผ่าน (ทั้งท่าแต่ละคำ และแบบทดสอบทั้งหมวด) ค่าจริงมาจาก server.py
export const store = {
  key: 'tsl-progress-v2',
  load() { try { return JSON.parse(localStorage.getItem(this.key)) || {}; } catch { return {}; } },
  save(p) { localStorage.setItem(this.key, JSON.stringify(p)); },
};
export const progress = Object.assign({ learned: {}, quiz: {} }, store.load());
export function markLearned(cat, word) {
  const list = progress.learned[cat] || (progress.learned[cat] = []);
  if (!list.includes(word)) { list.push(word); store.save(progress); }
}
export const isLearned = (cat, word) => (progress.learned[cat] || []).includes(word);
export const learnedCount = (cat) => cat.words.filter((w) => isLearned(cat.id, w.word)).length;
export const quizOf = (cat) => progress.quiz[cat.id] || null;
export const quizState = (cat) => { const q = quizOf(cat); return !q ? 'todo' : q.passed ? 'pass' : 'fail'; };
export const catById = (id) => DATA.categories.find((c) => c.id === id);
export const nextCat = (id) => { const i = DATA.categories.findIndex((c) => c.id === id); return DATA.categories[i + 1] || null; };
export const totalWords = () => DATA.categories.reduce((a, c) => a + c.words.length, 0);
export function firstUnlearned(c) {
  const i = c.words.findIndex((w) => !isLearned(c.id, w.word));
  return i < 0 ? 0 : i;
}

// ตั้งข้อมูลหมวดและคำที่ได้จาก /api/words
export function setData(d) { DATA = d; PASS = d.passScore || PASS; }
