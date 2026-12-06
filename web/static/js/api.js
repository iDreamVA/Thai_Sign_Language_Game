/* API เชื่อมต่อกับ Backend OOP (learning_api.py) */

// อ่านคำตอบ JSON ถ้า error ให้โยนข้อความที่อ่านรู้เรื่อง
// (FastAPI ตอบ detail เป็นข้อความ หรือเป็นรายการตอนข้อมูลไม่ครบ 422 และอาจไม่ใช่ JSON ตอน 500)
async function readJson(response) {
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const d = data && data.detail;
    const msg = Array.isArray(d) ? d.map((x) => `${(x.loc || []).join('.')}: ${x.msg}`).join(', ') : d;
    throw new Error(msg || `HTTP ${response.status} ${response.statusText}`);
  }
  if (data === null) throw new Error('คำตอบจากเซิร์ฟเวอร์ไม่ใช่ JSON');
  return data;
}

const postJson = (url, body, signal) =>
  fetch(url, {
    method: 'POST',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal,
  }).then(readJson);

// ดึงหมวดหมู่ทั้ง 10 หมวด พร้อมความคืบหน้าจาก ProgressTracker (แยกตาม IP)
export async function getCategoriesData() {
  const raw = await fetch('/api/categories', { cache: 'no-store' }).then(readJson);
  const categories = raw.map((cat) => ({
    id: String(cat.categoryId),
    categoryId: cat.categoryId,
    title: cat.name,
    progress: cat.progress,
    words: cat.words.map((w) => ({
      wordId: w.wordId,
      word: w.wordName,
      clip: w.videoPath ? w.videoPath.replace(/^\//, '') : null,
      targetPercent: w.targetPercent,
    })),
  }));
  const passScore = (categories[0]?.words[0]?.targetPercent ?? 50) / 100;
  return { categories, passScore };
}

// --- LearningSession API ---
export const startLearningSession = (catId) => postJson(`/api/learn/start/${catId}`);
export const evaluateLearningFrame = (base64Frame, signal) =>
  postJson('/api/learn/evaluate', { frame: base64Frame }, signal);
export const nextLearningWord = () => postJson('/api/learn/next');

// --- QuizSession API ---
export const startQuizSession = (catId) => postJson(`/api/quiz/start/${catId}`);
export const checkQuizFrame = (base64Frame, signal) =>
  postJson('/api/quiz/check', { frame: base64Frame }, signal);
export const nextQuizQuestion = () => postJson('/api/quiz/next');