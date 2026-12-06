/* API เชื่อมต่อกับ Backend OOP (learning_api.py) */

async function readJson(response) {
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || response.statusText);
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
  const raw = await fetch('/api/categories').then(readJson);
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