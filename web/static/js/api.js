/* API ของ backend (app.py) รูปแบบดูใน web/ASSETS.md */

// รายการหมวดและคำ: { categories:[{id,title,words:[{word,clip}]}], passScore, windowSeconds }
async function readJson(response) {
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || response.statusText);
  return data;
}

export const getWords = () => fetch('/api/words').then(readJson);

// ส่งภาพ JPEG หนึ่งเฟรมไปทำนาย query = sid, t, e, target
export const sendFrame = (query, jpeg, signal) =>
  fetch(`/api/frame?${query}`, { method: 'POST', body: jpeg, signal, headers: { 'Content-Type': 'image/jpeg' } }).then(readJson);
