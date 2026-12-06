/* กล้อง การส่งภาพไปทำนาย การวาดจุดมือ และการแปลผล */
import { sendFrame } from './api.js';
import { vocabulary } from './state.js';
import { $, esc, I, toast, sleep } from './ui.js';

/* ================= วาดจุดมือ ================= */
export const HAND_EDGES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
export function drawHands(canvas, hands, color, videoAspect) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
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
    ctx.lineWidth = Math.max(1.5, w / 420); ctx.beginPath();
    for (const [x, y] of p) { ctx.moveTo(x + r, y); ctx.arc(x, y, r, 0, Math.PI * 2); }
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke();
  }
}

function nextVideoFrame(video, signal) {
  return new Promise((resolve) => {
    const finish = () => { signal.removeEventListener('abort', cancel); resolve(); };
    const id = video.requestVideoFrameCallback ? video.requestVideoFrameCallback(finish) : requestAnimationFrame(finish);
    const cancel = () => {
      if (video.cancelVideoFrameCallback) video.cancelVideoFrameCallback(id);
      else cancelAnimationFrame(id);
      finish();
    };
    signal.addEventListener('abort', cancel, { once: true });
  });
}

/* ================= กล้องและการทำนาย ================= */
class CameraController {
  #sid = crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2);
  #stream = null;
  #opening = null;
  #video = null;
  #overlay = null;
  #target = null;
  #onResult = null;
  #controller = null;
  #epoch = 0;
  #grab = document.createElement('canvas');
  #color = '#F2B84B';

  get isOpen() { return this.#stream !== null; }

  setOverlayColor(color) { this.#color = color; }

  async #start() {
    if (this.#stream) return true;
    if (this.#opening) return this.#opening;
    try {
      const request = navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 }, facingMode: 'user' },
        audio: false,
      });
      const opening = request.then((stream) => {
        if (this.#opening !== opening) {
          stream.getTracks().forEach((track) => track.stop());
          return false;
        }
        this.#stream = stream;
        localStorage.setItem('tsl-camera-ok', '1');
        return true;
      }).catch((err) => { console.warn(err); return false; });
      this.#opening = opening;
      const ok = await opening;
      if (this.#opening === opening) this.#opening = null;
      return ok;
    } catch (err) {
      console.warn(err);
      return false;
    }
  }
  stop() {
    this.detach();
    this.#opening = null;
    if (this.#stream) { this.#stream.getTracks().forEach((t) => t.stop()); this.#stream = null; }
  }
  // ใส่ภาพกล้องลงในกล่อง .media แล้วเริ่มส่งภาพไปทำนาย
  #attach(box, onResult) {
    const wrap = document.createElement('div');
    wrap.className = 'fill';
    wrap.classList.toggle('mirror', this.#mirrored());
    wrap.innerHTML = '<video autoplay playsinline muted></video><canvas></canvas>';
    box.prepend(wrap);
    // ปุ่มกลับภาพซ้ายขวา (จำค่าไว้ในเครื่อง) กลับแค่ภาพที่เห็น ภาพที่ส่งไปทำนายไม่เปลี่ยน
    box.querySelector('.flip')?.remove();
    const flip = document.createElement('button');
    flip.className = 'flip'; flip.type = 'button';
    flip.title = 'กลับภาพซ้ายขวา'; flip.setAttribute('aria-label', 'กลับภาพซ้ายขวา');
    flip.innerHTML = I.flip;
    flip.setAttribute('aria-pressed', String(this.#mirrored()));
    flip.onclick = () => {
      const on = !this.#mirrored();
      localStorage.setItem('tsl-mirror', on ? '1' : '0');
      wrap.classList.toggle('mirror', on);
      flip.setAttribute('aria-pressed', String(on));
    };
    box.appendChild(flip);
    this.#video = $('video', wrap); this.#overlay = $('canvas', wrap);
    this.#video.srcObject = this.#stream;
    this.#onResult = onResult;
    this.#loop();
  }
  #mirrored() { return localStorage.getItem('tsl-mirror') !== '0'; } // ค่าเริ่มต้น: กลับภาพเหมือนส่องกระจก
  detach() { this.#controller?.abort(); this.#onResult = null; this.#video = null; this.#overlay = null; }
  // เปลี่ยนคำ: นับรอบใหม่ (epoch) ผลของภาพที่ส่งไปก่อนเปลี่ยนคำจะถูกทิ้ง
  setTarget(word) {
    this.#target = word;
    this.#epoch++;
    if (this.#overlay) drawHands(this.#overlay, [], this.#color);
  }

  async #loop() {
    this.#controller?.abort();
    const { signal } = this.#controller = new AbortController();
    const v = this.#video, canvas = this.#overlay, grab = this.#grab;
    const capture = grab.getContext('2d');
    const marks = new Map();
    let failures = 0, lastFrame = -1, lastUi, paintId = 0;
    const paint = (now) => {
      for (const [side, mark] of marks) {
        if (now - mark.seen > 140 || mark.epoch !== this.#epoch) { marks.delete(side); continue; }
        // Follow large movements quickly while smoothing small landmark jitter.
        const shift = Math.hypot(mark.points[0][0] - mark.aim[0][0], mark.points[0][1] - mark.aim[0][1]);
        const alpha = shift > 0.045 ? 0.85 : 0.52;
        mark.points = mark.points.map(([x, y], i) => [
          x + (mark.aim[i][0] - x) * alpha, y + (mark.aim[i][1] - y) * alpha,
        ]);
      }
      drawHands(canvas, [...marks.values()].map((mark) => mark.points), this.#color, v.videoWidth / v.videoHeight);
      paintId = marks.size ? requestAnimationFrame(paint) : 0;
    };
    signal.addEventListener('abort', () => cancelAnimationFrame(paintId), { once: true });
    while (!signal.aborted) {
      const w = v.videoWidth, h = v.videoHeight;
      if (!w || v.readyState < 2 || v.currentTime === lastFrame) { await nextVideoFrame(v, signal); continue; }
      lastFrame = v.currentTime;
      const scale = Math.min(1, 512 / Math.max(w, h));
      const width = Math.round(w * scale), height = Math.round(h * scale);
      if (grab.width !== width || grab.height !== height) { grab.width = width; grab.height = height; }
      capture.drawImage(v, 0, 0, width, height);
      const t = performance.now(), epoch = this.#epoch, target = this.#target;
      const blob = await new Promise((ok) => grab.toBlob(ok, 'image/jpeg', 0.75));
      if (!blob || signal.aborted || epoch !== this.#epoch) continue;
      try {
        const q = new URLSearchParams({ sid: this.#sid, t, e: epoch, target });
        const data = await sendFrame(q, blob, signal);
        if (signal.aborted) break;
        failures = 0;
        if (epoch !== this.#epoch || (data.result && data.result.target !== target)) continue;
        const ui = `${epoch}:${data.state}:${data.hands.length > 0}:${data.result?.score}`;
        if (ui !== lastUi) { this.#onResult?.(data); lastUi = ui; }
        const seen = performance.now();
        data.hands.forEach((aim, i) => {
          const side = data.handSides?.[i] ?? i;
          const previous = marks.get(side);
          const points = previous?.epoch === epoch ? previous.points : aim;
          marks.set(side, { points, aim, seen, epoch });
        });
        if (!paintId && marks.size) paintId = requestAnimationFrame(paint);
      } catch (err) {
        if (signal.aborted) break;
        if (++failures === 3) toast('รับผลจากเซิร์ฟเวอร์ไม่ได้ ลองเปิดหน้าเว็บใหม่');
        await sleep(800);
      }
    }
  }

  // ขอเปิดกล้อง: ถ้าเคยอนุญาตแล้วเปิดเลย ถ้ายังให้ถามก่อนตามดีไซน์
  require(box, onResult) {
    const begin = async () => {
      showCameraMsg(box, 'กำลังเปิดกล้อง…', 'ถ้าเบราว์เซอร์ถาม ให้กด "อนุญาต"', null);
      const ok = await this.#start();
      if (!box.isConnected) return;
      if (!ok) {
        const why = !window.isSecureContext
          ? 'เบราว์เซอร์เปิดกล้องให้เฉพาะเว็บที่เปิดผ่าน http://127.0.0.1 หรือ https เท่านั้น'
          : 'กดรูปกล้องที่แถบที่อยู่ของเบราว์เซอร์ แล้วเลือก "อนุญาต" หรือเช็กว่ามีกล้องต่ออยู่และไม่มีโปรแกรมอื่นใช้อยู่';
        showCameraMsg(box, 'เปิดกล้องไม่ได้', why, begin, 'ลองอีกครั้ง');
        return;
      }
      box.querySelectorAll('.media-msg').forEach((n) => n.remove());
      this.#attach(box, onResult);
      // ภาพไม่ขึ้นภายใน 5 วินาที ให้บอกและลองใหม่ได้
      const video = this.#video;
      setTimeout(() => {
        if (box.isConnected && this.#video === video && video && video.readyState < 2) {
          this.stop();
          showCameraMsg(box, 'ภาพจากกล้องไม่ขึ้น', 'ปิดโปรแกรมอื่นที่ใช้กล้องอยู่ แล้วลองอีกครั้ง', begin, 'ลองอีกครั้ง');
        }
      }, 5000);
    };
    // เปิดกล้องอยู่แล้ว หรือเคยอนุญาตแล้ว ก็เปิดต่อเลย ไม่ต้องถามซ้ำ
    if (this.#stream || this.#opening || localStorage.getItem('tsl-camera-ok')) { begin(); return; }
    // ยังไม่เคยอนุญาต: แสดงปุ่มในกรอบกล้อง กดแล้วเปิดกล้องทันที (เบราว์เซอร์จะถามสิทธิ์เอง)
    showCameraMsg(box, 'กล้องยังไม่เปิด', 'กดปุ่มด้านล่าง แล้วกด "อนุญาต" ตอนเบราว์เซอร์ถาม', begin);
  }
}

export const Camera = new CameraController();
export function showCameraMsg(box, title, text, onClick, label = 'เปิดกล้อง') {
  box.querySelectorAll('.media-msg').forEach((n) => n.remove());
  const msg = document.createElement('div');
  msg.className = 'media-msg';
  msg.innerHTML = `<div><b>${onClick ? '' : '<i class="wait"></i>'}${esc(title)}</b><span class="msg-t">${esc(text)}</span>${onClick ? `<div style="margin-top:14px"><button class="btn p sm">${esc(label)}</button></div>` : ''}</div>`;
  if (onClick) $('button', msg).onclick = onClick;
  box.appendChild(msg);
}

// แปลผลจากเซิร์ฟเวอร์เป็นสถานะที่คนอ่านเข้าใจ
export function readResult(data, quiz) {
  if (!data) return { cls: 'idle', label: 'ยังไม่เริ่ม', hint: 'เปิดกล้องแล้วทำท่าตามคลิป', cap: '', score: null };
  if (data.state === 'nohand') return { cls: 'idle', label: 'ยังไม่เห็นมือ', hint: 'ยกมือให้อยู่ในกรอบ ให้เห็นทั้งมือและไหล่', cap: 'ยกมือให้อยู่ในกรอบ', score: null };
  if (data.state === 'collecting' || !data.result) return { cls: 'idle', label: 'กำลังดูท่า…', hint: 'ทำท่าให้ครบในราว 2 วินาที', cap: 'เจอมือแล้ว · ทำท่าต่อได้เลย', score: null };
  const s = data.result.score;
  const { passScore } = vocabulary;
  const cap = data.hands.length ? 'เจอมือแล้ว' : 'ยกมือให้อยู่ในกรอบ';
  if (s >= passScore) return { cls: 'ok', label: 'ผ่านแล้ว', hint: 'ทำได้ดี ไปคำต่อไปได้เลย', cap, score: s };
  if (s >= passScore * 0.6) return { cls: 'near', label: 'ใกล้แล้ว', hint: 'ให้เห็นมือและไหล่ แล้วลองทำท่าอีกครั้ง', cap, score: s };
  const hint = quiz ? 'ยังไม่ตรง ลองนึกท่าอีกครั้งแล้วทำช้า ๆ' : 'ยังไม่ตรง ลองดูท่าอีกรอบแล้วทำตาม';
  return { cls: 'near', label: 'ยังไม่ใช่', hint, cap, score: s };
}
export function setViewfinder(data, cls) {
  const vf = $('#vf');
  if (!vf) return;
  vf.className = `vf${data && data.hands.length ? (cls === 'near' ? ' near' : ' on') : ''}`;
}
