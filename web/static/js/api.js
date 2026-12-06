/* API ของเซิร์ฟเวอร์ (web/server.py) ทั้งหมดอยู่ที่นี่ รูปแบบดูใน web/ASSETS.md */

// รายการหมวดและคำ: { categories:[{id,title,words:[{word,clip}]}], passScore, windowSeconds }
export const getWords = () => fetch('/api/words').then((r) => r.json());

// ส่งภาพ JPEG หนึ่งเฟรมไปทำนาย query = sid, t, e, target
export const sendFrame = (query, jpeg) =>
  fetch(`/api/frame?${query}`, { method: 'POST', body: jpeg, headers: { 'Content-Type': 'image/jpeg' } }).then((r) => r.json());

// ล้างท่าที่เซิร์ฟเวอร์เก็บไว้ของ sid นี้ (ไม่ต้องรอผล)
export const resetSession = (sid) => fetch(`/api/reset?sid=${sid}`, { method: 'POST' }).catch(() => {});
