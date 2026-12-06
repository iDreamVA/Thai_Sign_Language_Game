/* กล้อง การส่งภาพไปทำนาย การวาดจุดมือ และการแปลผล */
import { sendFrame, resetSession } from './api.js';
import { PASS } from './state.js';
import { $, esc, I, toast, sleep } from './ui.js';

/* ================= วาดจุดมือ ================= */
export const HAND_EDGES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
export function drawHands(canvas, hands, color, videoAspect) {
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  const w = Math.round(rect.width * dpr), h = Math.round(rect.height * dpr);
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, w, h);
  if (!hands || !hands.length) return;
  // วิดีโอแสดงแบบ object-fit: cover จึงต้องแปลงพิกัดภาพเต็มให้ตรงกับส่วนที่เห็น
  const va = videoAspect || w / h;
  const sw = Math.max(w, h * va), sh = Math.max(h, w / va);
  const ox = (w - sw) / 2, oy = (h - sh) / 2;
  const r = Math.max(3, w / 170), lw = Math.max(2, w / 280);
  ctx.strokeStyle = color; ctx.lineCap = 'round';
  for (const hand of hands) {
    const p = hand.map(([x, y]) => [ox + x * sw, oy + y * sh]);
    ctx.lineWidth = lw; ctx.beginPath();
    for (const [a, b] of HAND_EDGES) { ctx.moveTo(p[a][0], p[a][1]); ctx.lineTo(p[b][0], p[b][1]); }
    ctx.stroke();
    ctx.lineWidth = Math.max(1.5, w / 420);
    for (const [x, y] of p) { ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke(); }
  }
}

/* ================= กล้องและการทำนาย ================= */
export const Camera = {
  sid: (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2)),
  stream: null, video: null, overlay: null, target: null, onResult: null,
  running: false, token: 0, epoch: 0, grab: document.createElement('canvas'), color: '#F2B84B',

  async start() {
    if (this.stream) return true;
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }, audio: false });
      localStorage.setItem('tsl-camera-ok', '1');
      return true;
    } catch (err) {
      console.warn(err);
      return false;
    }
  },
  stop() {
    this.running = false; this.token++;
    if (this.stream) { this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; }
  },
  // ใส่ภาพกล้องลงในกล่อง .media แล้วเริ่มส่งภาพไปทำนาย
  attach(box, onResult) {
    const wrap = document.createElement('div');
    wrap.className = 'fill';
    wrap.classList.toggle('mirror', this.mirrored());
    wrap.innerHTML = '<video autoplay playsinline muted></video><canvas></canvas>';
    box.prepend(wrap);
    // ปุ่มกลับภาพซ้ายขวา (จำค่าไว้ในเครื่อง) กลับแค่ภาพที่เห็น ภาพที่ส่งไปทำนายไม่เปลี่ยน
    box.querySelector('.flip')?.remove();
    const flip = document.createElement('button');
    flip.className = 'flip'; flip.type = 'button';
    flip.title = 'กลับภาพซ้ายขวา'; flip.setAttribute('aria-label', 'กลับภาพซ้ายขวา');
    flip.innerHTML = I.flip;
    flip.setAttribute('aria-pressed', String(this.mirrored()));
    flip.onclick = () => {
      const on = !this.mirrored();
      localStorage.setItem('tsl-mirror', on ? '1' : '0');
      wrap.classList.toggle('mirror', on);
      flip.setAttribute('aria-pressed', String(on));
    };
    box.appendChild(flip);
    this.video = $('video', wrap); this.overlay = $('canvas', wrap);
    this.video.srcObject = this.stream;
    this.onResult = onResult;
    this.loop();
  },
  mirrored() { return localStorage.getItem('tsl-mirror') !== '0'; }, // ค่าเริ่มต้น: กลับภาพเหมือนส่องกระจก
  detach() { this.running = false; this.token++; this.onResult = null; this.video = null; },
  // เปลี่ยนคำ: นับรอบใหม่ (epoch) ผลของภาพที่ส่งไปก่อนเปลี่ยนคำจะถูกทิ้ง
  setTarget(word) { this.target = word; this.epoch++; this.reset(); },
  reset() { resetSession(this.sid); },

  async loop() {
    const token = ++this.token;
    this.running = true;
    const v = this.video;
    await new Promise((ok) => (v.readyState >= 2 ? ok() : v.addEventListener('loadeddata', ok, { once: true })));
    let failures = 0;
    while (this.running && token === this.token) {
      const w = v.videoWidth, h = v.videoHeight;
      if (!w) { await sleep(100); continue; }
      const scale = Math.min(1, 640 / w);
      this.grab.width = Math.round(w * scale); this.grab.height = Math.round(h * scale);
      this.grab.getContext('2d').drawImage(v, 0, 0, this.grab.width, this.grab.height);
      const t = performance.now(), epoch = this.epoch;
      const blob = await new Promise((ok) => this.grab.toBlob(ok, 'image/jpeg', 0.75));
      try {
        const q = `sid=${this.sid}&t=${t.toFixed(1)}&e=${epoch}` + (this.target ? `&target=${encodeURIComponent(this.target)}` : '');
        const data = await sendFrame(q, blob);
        if (token !== this.token) break;
        failures = 0;
        if (data.error) throw new Error(data.error);
        if (epoch === this.epoch && (!data.result || data.result.target === this.target)) this.onResult && this.onResult(data);
        if (this.overlay) drawHands(this.overlay, data.hands, this.color, v.videoWidth / v.videoHeight);
      } catch (err) {
        if (token !== this.token) break;
        if (++failures === 3) toast('ต่อเซิร์ฟเวอร์ไม่ได้ ให้เปิดเว็บผ่าน server.py (ดู web/README.md)');
        await sleep(800);
      }
    }
  },
};

// ขอเปิดกล้อง: ถ้าเคยอนุญาตแล้วเปิดเลย ถ้ายังให้ถามก่อนตามดีไซน์
export function requireCamera(box, onResult) {
  const begin = async () => {
    showCameraMsg(box, 'กำลังเปิดกล้อง…', 'ถ้าเบราว์เซอร์ถาม ให้กด "อนุญาต"', null);
    const ok = await Camera.start();
    if (!box.isConnected) return;
    if (!ok) {
      const why = !window.isSecureContext
        ? 'เบราว์เซอร์เปิดกล้องให้เฉพาะเว็บที่เปิดผ่าน http://127.0.0.1 หรือ https เท่านั้น'
        : 'กดรูปกล้องที่แถบที่อยู่ของเบราว์เซอร์ แล้วเลือก "อนุญาต" หรือเช็กว่ามีกล้องต่ออยู่และไม่มีโปรแกรมอื่นใช้อยู่';
      showCameraMsg(box, 'เปิดกล้องไม่ได้', why, begin, 'ลองอีกครั้ง');
      return;
    }
    box.querySelectorAll('.media-msg').forEach((n) => n.remove());
    Camera.attach(box, onResult);
    // ภาพไม่ขึ้นภายใน 5 วินาที ให้บอกและลองใหม่ได้
    const video = Camera.video;
    setTimeout(() => {
      if (box.isConnected && Camera.video === video && video && video.readyState < 2) {
        Camera.stop();
        showCameraMsg(box, 'ภาพจากกล้องไม่ขึ้น', 'ปิดโปรแกรมอื่นที่ใช้กล้องอยู่ แล้วลองอีกครั้ง', begin, 'ลองอีกครั้ง');
      }
    }, 5000);
  };
  // เปิดกล้องอยู่แล้ว หรือเคยอนุญาตแล้ว ก็เปิดต่อเลย ไม่ต้องถามซ้ำ
  if (Camera.stream || localStorage.getItem('tsl-camera-ok')) { begin(); return; }
  // ยังไม่เคยอนุญาต: แสดงปุ่มในกรอบกล้อง กดแล้วเปิดกล้องทันที (เบราว์เซอร์จะถามสิทธิ์เอง)
  showCameraMsg(box, 'กล้องยังไม่เปิด', 'กดปุ่มด้านล่าง แล้วกด "อนุญาต" ตอนเบราว์เซอร์ถาม', begin);
}
export function showCameraMsg(box, title, text, onClick, label = 'เปิดกล้อง') {
  box.querySelectorAll('.media-msg').forEach((n) => n.remove());
  const msg = document.createElement('div');
  msg.className = 'media-msg';
  msg.innerHTML = `<div><b>${onClick ? '' : '<i class="wait"></i>'}${esc(title)}</b><span class="msg-t">${esc(text)}</span>${onClick ? `<div style="margin-top:14px"><button class="btn p sm">${esc(label)}</button></div>` : ''}</div>`;
  if (onClick) $('button', msg).onclick = onClick;
  box.appendChild(msg);
}

// แปลผลจากเซิร์ฟเวอร์เป็นสถานะที่คนอ่านเข้าใจ
export function readResult(data, target, quiz) {
  if (!data) return { cls: 'idle', label: 'ยังไม่เริ่ม', hint: 'เปิดกล้องแล้วทำท่าตามคลิป', cap: '', score: null };
  if (data.state === 'nohand') return { cls: 'idle', label: 'ยังไม่เห็นมือ', hint: 'ยกมือให้อยู่ในกรอบ ให้เห็นทั้งมือและไหล่', cap: 'ยกมือให้อยู่ในกรอบ', score: null };
  if (data.state === 'collecting' || !data.result) return { cls: 'idle', label: 'กำลังดูท่า…', hint: 'ทำท่าแล้วค้างไว้ราว 2 วินาที', cap: 'เจอมือแล้ว · ทำท่าค้างไว้', score: null };
  const s = data.result.score || 0;
  const cap = data.hands.length ? 'เจอมือแล้ว · ทำท่าค้างไว้' : 'ยกมือให้อยู่ในกรอบ';
  if (s >= PASS) return { cls: 'ok', label: 'ผ่านแล้ว', hint: 'ทำได้ดี ไปคำต่อไปได้เลย', cap, score: s };
  if (s >= PASS * 0.6) return { cls: 'near', label: 'ใกล้แล้ว', hint: 'ยกมือให้อยู่กลางจอ ทำช้า ๆ แล้วค้างไว้ 2–3 วินาที', cap, score: s };
  const top = data.result.top;
  let hint = quiz ? 'ยังไม่ตรง ลองนึกท่าอีกครั้งแล้วทำช้า ๆ' : 'ยังไม่ตรง ลองดูท่าอีกรอบแล้วทำตาม';
  if (!quiz && top && top !== target && data.result.topScore >= 0.4) hint = `ตอนนี้ดูคล้ายคำว่า "${top}" ลองดูท่าอีกรอบ`;
  return { cls: 'near', label: 'ยังไม่ใช่', hint, cap, score: s };
}
export function setViewfinder(data, cls) {
  const vf = $('#vf');
  if (!vf) return;
  vf.className = `vf${data && data.hands.length ? (cls === 'near' ? ' near' : ' on') : ''}`;
}
