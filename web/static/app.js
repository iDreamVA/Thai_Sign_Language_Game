'use strict';

/* ================= ข้อมูลและความคืบหน้า ================= */
let DATA = null;           // { categories:[{id,title,words:[{word,clip}]}], passScore }
let PASS = 0.5;            // คะแนนที่ถือว่าผ่าน (ทั้งท่าแต่ละคำ และแบบทดสอบทั้งหมวด) ค่าจริงมาจาก server.py
const view = document.getElementById('view');
const $ = (sel, root = document) => root.querySelector(sel);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = (s) => Math.round((s || 0) * 100);

const store = {
  key: 'tsl-progress-v2',
  load() { try { return JSON.parse(localStorage.getItem(this.key)) || {}; } catch { return {}; } },
  save(p) { localStorage.setItem(this.key, JSON.stringify(p)); },
};
let progress = Object.assign({ learned: {}, quiz: {} }, store.load());
function markLearned(cat, word) {
  const list = progress.learned[cat] || (progress.learned[cat] = []);
  if (!list.includes(word)) { list.push(word); store.save(progress); }
}
const isLearned = (cat, word) => (progress.learned[cat] || []).includes(word);
const learnedCount = (cat) => cat.words.filter((w) => isLearned(cat.id, w.word)).length;
const quizOf = (cat) => progress.quiz[cat.id] || null;
const quizState = (cat) => { const q = quizOf(cat); return !q ? 'todo' : q.passed ? 'pass' : 'fail'; };
const catById = (id) => DATA.categories.find((c) => c.id === id);
const nextCat = (id) => { const i = DATA.categories.findIndex((c) => c.id === id); return DATA.categories[i + 1] || null; };
const totalWords = () => DATA.categories.reduce((a, c) => a + c.words.length, 0);
function firstUnlearned(c) {
  const i = c.words.findIndex((w) => !isLearned(c.id, w.word));
  return i < 0 ? 0 : i;
}

/* ================= คำถามในแบบทดสอบ (ตัวอย่าง) =================
   ทุกข้อถามเป็นสถานการณ์ คำตอบคือท่าของคำนั้น */
const QUESTIONS = {
  // ทักทายและมารยาท
  'สวัสดี': 'เจอเพื่อนวัยเดียวกันตอนเช้า ทักทายด้วยท่าอะไร', 'สบายดี': 'เพื่อนถามว่าช่วงนี้เป็นยังไงบ้าง ตอบว่าอะไร',
  'ขอบคุณ': 'มีคนให้ของ ต้องทำท่าอะไร', 'ขอโทษ': 'เดินชนเพื่อน ต้องทำท่าอะไร',
  // คำถามในบทสนทนา
  'ทำไม': 'อยากรู้เหตุผลของเรื่องหนึ่ง ต้องถามว่าอะไร', 'ที่ไหน': 'อยากรู้ว่าห้องน้ำอยู่ตรงไหน ต้องถามว่าอะไร',
  'อะไร': 'เห็นของแปลก ๆ อยากรู้ว่าเป็นของแบบไหน ถามว่าอะไร',
  // แนะนำตัวและครอบครัว
  'ฉัน': 'อยากพูดถึงตัวเอง ใช้ท่าไหน (ทำได้ 2 ท่า)', 'คุณ': 'อยากพูดถึงคนที่คุยอยู่ด้วย ใช้ท่าไหน',
  'ชื่อ': 'จะแนะนำว่าตัวเองเรียกว่าอะไร ต้องใช้คำไหน', 'น้อง': 'คนในบ้านที่เกิดทีหลังเรา เรียกว่าอะไร',
  'พี่': 'คนในบ้านที่เกิดก่อนเรา เรียกว่าอะไร', 'ยาย': 'แม่ของแม่ เรียกว่าอะไร',
  'แฟน': 'คนที่คบหาเป็นคนรัก เรียกว่าอะไร', 'แม่': 'คนที่ให้กำเนิดเรา เรียกว่าอะไร',
  'แมว': 'สัตว์เลี้ยงในบ้านที่ร้องเหมียว ๆ คืออะไร',
  // กิจกรรมในชีวิตประจำวัน
  'กิน': 'หิวแล้ว อยากบอกว่าจะไปทานอาหาร ใช้ท่าไหน', 'ทำงาน': 'ผู้ใหญ่ออกจากบ้านทุกเช้าเพื่อหาเงิน เรียกว่าอะไร',
  'เที่ยว': 'ปิดเทอมไปทะเลกับครอบครัว เรียกว่าอะไร', 'เรียน': 'นักเรียนนั่งฟังครูสอนในห้อง เรียกว่าอะไร',
  'ไป': 'จะออกจากที่นี่ไปที่อื่น ใช้ท่าไหน', 'อยู่บ้าน': 'วันนี้ไม่ไปไหนเลย บอกเพื่อนว่าอะไร',
  // ความรู้สึกและอาการทางกาย
  'ดี': 'เพื่อนทำการบ้านเสร็จเรียบร้อย ชมว่าอะไร', 'ชอบ': 'เห็นของที่ถูกใจมาก บอกว่าอย่างไร',
  'ง่วง': 'นอนดึกมาก ตาจะปิดอยู่แล้ว รู้สึกอย่างไร', 'กลัว': 'ดูหนังผีแล้วตัวสั่น รู้สึกอย่างไร',
  'เหงา': 'อยู่คนเดียว ไม่มีใครคุยด้วย รู้สึกอย่างไร', 'เหนื่อย': 'วิ่งมาไกลจนหอบ รู้สึกอย่างไร',
  'ร้อน': 'ยืนกลางแดดเดือนเมษายน รู้สึกอย่างไร', 'โกรธ': 'มีคนแกล้งจนไม่พอใจมาก รู้สึกอย่างไร',
  // สถานที่รอบตัว
  'กรุงเทพ': 'เมืองหลวงของประเทศไทยคือที่ไหน', 'ตลาด': 'ที่ที่แม่ไปซื้อผักและปลาคือที่ไหน',
  'บ้าน': 'ที่ที่เรากลับไปนอนทุกคืนคือที่ไหน', 'โรงเรียน': 'ที่ที่นักเรียนไปเรียนทุกวันคือที่ไหน',
  // วันและเวลา
  'วันนี้': 'ไม่ใช่เมื่อวาน ไม่ใช่พรุ่งนี้ คือวันไหน', 'พรุ่งนี้': 'วันถัดจากวันนี้ เรียกว่าอะไร',
  'เช้า': 'ช่วงที่พระอาทิตย์เพิ่งขึ้น เรียกว่าอะไร', 'วันหยุด': 'วันที่ไม่ต้องไปโรงเรียนและไม่ต้องทำงาน เรียกว่าอะไร',
  // ชีวิตและความสัมพันธ์
  'เกิด': 'วันแรกที่เรามาบนโลกนี้ เรียกว่าวันอะไร', 'แต่งงาน': 'สองคนรักกันแล้วจัดงานใช้ชีวิตคู่ เรียกว่าอะไร',
  'โสด': 'คนที่ยังไม่มีแฟน เรียกว่าอะไร', 'ด้วยกัน': 'ชวนเพื่อนไปพร้อมกันหลายคน ใช้คำว่าอะไร',
  // อาหารในชีวิตประจำวัน
  'ข้าว': 'อาหารหลักที่คนไทยกินทุกมื้อคืออะไร', 'ไข่': 'แม่ไก่ออกอะไรมาให้เราทอดกิน',
  'ขนมปัง': 'ของกินอบจากแป้ง ทาแยมกินตอนเช้าคืออะไร',
  // ภาษามือและการสื่อสาร
  'ภาษามือ': 'คนหูหนวกใช้อะไรคุยกัน', 'หูหนวก': 'คนที่ไม่ได้ยินเสียง เรียกว่าอะไร',
  'ถาม': 'ไม่เข้าใจที่ครูสอน ต้องทำอะไร', 'เรียก': 'อยากให้เพื่อนที่อยู่ไกล ๆ หันมา ต้องทำอะไร',
  'อย่า': 'น้องจะเอามือจับของร้อน ต้องห้ามว่าอะไร',
};
const questionOf = (w) => QUESTIONS[w] || `ทำท่าของคำว่า "${w}"`;

/* ================= ไอคอน ================= */
const I = {
  flip: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18"/><path d="M8 7 3 12l5 5V7z"/><path d="M16 7l5 5-5 5V7z"/></svg>',
  arrow: '<svg class="arr" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  back: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
  replay: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
  play: '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>',
  playLine: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M7 4.5v15l12-7.5z"/></svg>',
  camera: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/></svg>',
  check: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
  retry: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
};
const silhouette = () => '<svg class="sil-svg" viewBox="0 0 400 300" preserveAspectRatio="xMidYMax meet" aria-hidden="true"><circle cx="200" cy="112" r="44"/><path d="M96 300v-46c0-54 47-90 104-90s104 36 104 90v46z"/></svg>';
const viewfinder = () => '<div class="vf" id="vf"><i class="a"></i><i class="b"></i><i class="c"></i><i class="d"></i></div>';

/* ================= วาดจุดมือ ================= */
const HAND_EDGES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
function drawHands(canvas, hands, color, videoAspect) {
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

/* ================= กล่องข้อความ ================= */
const modalEl = document.getElementById('modal');
function openModal({ icon, title, text, chips = [], actions, celebrate = false }) {
  $('#mdl-icon').innerHTML = icon;
  $('#mdl-title').textContent = title;
  $('#mdl-text').textContent = text;
  $('#mdl-chips').innerHTML = chips.map((c) => `<span class="chip">${esc(c)}</span>`).join('');
  const box = $('#mdl-actions');
  box.innerHTML = '';
  actions.forEach((a) => {
    const b = document.createElement('button');
    b.className = `btn ${a.primary ? 'p' : 's'}`;
    b.innerHTML = esc(a.label) + (a.arrow ? I.arrow : '');
    b.onclick = () => { closeModal(); a.onClick && a.onClick(); };
    box.appendChild(b);
  });
  modalEl.classList.toggle('win', celebrate);
  modalEl.hidden = false;
  if (celebrate) Fx.fireworks();
  box.lastElementChild && box.lastElementChild.focus();
}
function closeModal() { modalEl.hidden = true; }
modalEl.addEventListener('click', (e) => { if (e.target === modalEl) closeModal(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !modalEl.hidden) closeModal(); });

let toastTimer;
function toast(msg) {
  let t = $('.toast');
  if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 3200);
}

/* ================= กล้องและการทำนาย ================= */
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
const Camera = {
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
  reset() { fetch(`/api/reset?sid=${this.sid}`, { method: 'POST' }).catch(() => {}); },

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
        const res = await fetch(`/api/frame?${q}`, { method: 'POST', body: blob, headers: { 'Content-Type': 'image/jpeg' } });
        const data = await res.json();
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
function requireCamera(box, onResult) {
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
function showCameraMsg(box, title, text, onClick, label = 'เปิดกล้อง') {
  box.querySelectorAll('.media-msg').forEach((n) => n.remove());
  const msg = document.createElement('div');
  msg.className = 'media-msg';
  msg.innerHTML = `<div><b>${onClick ? '' : '<i class="wait"></i>'}${esc(title)}</b><span class="msg-t">${esc(text)}</span>${onClick ? `<div style="margin-top:14px"><button class="btn p sm">${esc(label)}</button></div>` : ''}</div>`;
  if (onClick) $('button', msg).onclick = onClick;
  box.appendChild(msg);
}

// แปลผลจากเซิร์ฟเวอร์เป็นสถานะที่คนอ่านเข้าใจ
function readResult(data, target, quiz) {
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
function setViewfinder(data, cls) {
  const vf = $('#vf');
  if (!vf) return;
  vf.className = `vf${data && data.hands.length ? (cls === 'near' ? ' near' : ' on') : ''}`;
}

/* ================= หน้าแรก ================= */
function renderHome() {
  Camera.stop();
  const start = DATA.categories.find((c) => quizState(c) !== 'pass') || DATA.categories[0];
  const greet = DATA.categories.flatMap((c) => c.words.map((w, i) => ({ c, w, i }))).find((x) => x.w.word === 'สวัสดี');
  view.innerHTML = `
  <section class="home wrap">
    <div class="hero">
      <div class="hero-text">
        <h1><span>ฝึกภาษามือ</span><span class="ac">คือง่ายอะ</span></h1>
        <div class="cta">
          <a class="btn p" href="#/learn/${start.id}/${firstUnlearned(start)}">เริ่มเรียน ${I.arrow}</a>
          <p>ดูคลิป ทำท่าตามหน้ากล้อง แล้วดูว่าทำได้ตรงกี่&nbsp;%</p>
        </div>
      </div>
      <div class="media" id="demo">
        ${greet && greet.w.clip ? `<video src="${encodeURI(greet.w.clip)}" playsinline muted loop preload="metadata"></video>` : ''}
        <span class="tag">ตัวอย่าง</span>
        <button class="play" id="demo-play" aria-label="ดูตัวอย่างท่า สวัสดี">${I.play}</button>
        <span class="tag bottom">สวัสดี · <b class="ac" id="demo-pct" style="font-weight:500">0%</b></span>
      </div>
    </div>
  </section>`;
  setTimeout(() => Fx.number($('#demo-pct'), 82, { suffix: '%', ms: 1400 }), 350);
  const vid = $('#demo video'), play = $('#demo-play');
  play.onclick = () => {
    if (vid) { vid.play(); play.hidden = true; vid.onclick = () => { vid.pause(); play.hidden = false; }; return; }
    if (greet) location.hash = `#/learn/${greet.c.id}/${greet.i}`;
  };
}

/* ================= เลือกหมวดเรียน ================= */
function renderLearnList() {
  Camera.stop();
  view.innerHTML = `
  <section class="list wrap">
    <div class="list-head"><h1>เลือกหมวดเรียน</h1><span>${DATA.categories.length} หมวด · ${totalWords()} คำ</span></div>
    <div class="grid2 lgrid">${DATA.categories.map((c) => {
      const n = c.words.length, done = learnedCount(c), passed = quizState(c) === 'pass';
      const state = passed ? 'ผ่านแล้ว' : done ? `${done}/${n}` : 'ยังไม่เริ่ม';
      return `<article class="card lcard${passed ? ' done' : ''}">
        <div class="lcard-head"><h2><a href="#/learn/${c.id}/${firstUnlearned(c)}">${esc(c.title)}</a></h2><span>${n} คำ</span></div>
        <div class="chips">${c.words.map((w, i) => `<a class="chip ${isLearned(c.id, w.word) ? 'done' : 'todo'}" href="#/learn/${c.id}/${i}">${esc(w.word)}</a>`).join('')}</div>
        <div class="lcard-foot"><span class="bar"><i style="width:${passed ? 100 : (done / n) * 100}%"></i></span>
          <span class="lstate${!passed && done ? ' num' : ''}">${state}</span></div>
      </article>`;
    }).join('')}</div>
  </section>`;
  // คลิกที่ว่างในการ์ดก็เข้าเรียนหมวดนั้นได้
  view.querySelectorAll('.lcard').forEach((card, i) => {
    card.style.cursor = 'pointer';
    card.addEventListener('click', (e) => {
      if (e.target.closest('a')) return;
      const c = DATA.categories[i];
      location.hash = `#/learn/${c.id}/${firstUnlearned(c)}`;
    });
  });
  fitChips(); document.fonts?.ready.then(fitChips);
}

/* การ์ดหมวดเรียน: ถ้าชิปคำล้นการ์ด ให้ซ่อนคำท้าย ๆ แล้วแสดง "+N" แทนการตัดครึ่งแถว */
function fitChips() {
  view.querySelectorAll('.lcard .chips').forEach((box) => {
    box.querySelector('.more')?.remove();
    const chips = [...box.querySelectorAll('.chip')];
    chips.forEach((c) => { c.hidden = false; });
    if (!box.clientHeight) return;
    const fits = (el) => el.offsetTop - box.offsetTop + el.offsetHeight <= box.clientHeight + 1;
    if (chips.every(fits)) return;
    const more = document.createElement('span');
    more.className = 'chip more';
    box.append(more);
    let shown = chips.length;
    do { chips[--shown].hidden = true; more.textContent = `+${chips.length - shown}`; } while (shown > 0 && !fits(more));
  });
}
let fitTimer = 0;
window.addEventListener('resize', () => { clearTimeout(fitTimer); fitTimer = setTimeout(fitChips, 80); });

/* ================= เลือกหมวดทดสอบ ================= */
let quizFilter = 'all';
function renderQuizList() {
  Camera.stop();
  const order = { fail: 0, todo: 1, pass: 2 };
  const cats = DATA.categories.map((c, i) => ({ c, i, s: quizState(c) })).sort((a, b) => order[a.s] - order[b.s] || a.i - b.i);
  const count = (s) => cats.filter((x) => x.s === s).length;
  const shown = cats.filter((x) => quizFilter === 'all' || x.s === quizFilter);
  const tabs = [['all', 'ทั้งหมด', cats.length], ['todo', 'ยังไม่ทำ', count('todo')], ['fail', 'ไม่ผ่าน', count('fail')], ['pass', 'ผ่านแล้ว', count('pass')]];
  view.innerHTML = `
  <section class="list wrap">
    <div class="list-head"><h1>เลือกหมวดทดสอบ</h1><span>ผ่านแล้ว ${count('pass')} จาก ${cats.length} หมวด</span></div>
    <div class="tabs" role="tablist">${tabs.map(([k, label, n]) => `<button role="tab" class="${k}${quizFilter === k ? ' on' : ''}" data-f="${k}" aria-selected="${quizFilter === k}">${label} <b>${n}</b></button>`).join('')}</div>
    <div class="grid2 qgrid">${shown.length ? shown.map(({ c, s }) => {
      const q = quizOf(c), n = c.words.length;
      const badge = { todo: 'ยังไม่ทำ', fail: 'ไม่ผ่าน', pass: 'ผ่านแล้ว' }[s];
      const text = s === 'todo' ? 'ยังไม่เคยทำแบบทดสอบหมวดนี้'
        : s === 'fail' ? `ล่าสุดได้ ${pct(q.last)}% ต้องได้ ${pct(PASS)}% ขึ้นไปถึงจะผ่าน`
          : `ถูก ${q.correct} จาก ${q.total} ข้อ`;
      const width = q ? pct(q.last) : 0;
      const btn = s === 'pass' ? `<a class="btn s sm" href="#/quiz/${c.id}">ทำอีกครั้ง</a>`
        : `<a class="btn p sm" href="#/quiz/${c.id}">${s === 'fail' ? 'ทำอีกครั้ง' : 'เริ่มทำ'} ${I.arrow}</a>`;
      return `<article class="card qcard ${s}" data-cat="${c.id}">
        <div class="qcard-head"><h2>${esc(c.title)}</h2><span class="badge ${s}">${badge}</span></div>
        <p>${text}</p>
        <div class="qcard-foot"><div class="track ${s === 'fail' ? 'near' : ''}"><i style="width:${width}%"></i></div><span>${n} ข้อ</span>${btn}</div>
      </article>`;
    }).join('') : '<div class="empty">ยังไม่มีหมวดในกลุ่มนี้</div>'}</div>
  </section>`;
  view.querySelectorAll('.tabs button').forEach((b) => { b.onclick = () => { quizFilter = b.dataset.f; renderQuizList(); Fx.reveal(view, '.grid2 > *'); }; });
  // คลิกที่ว่างในการ์ดก็เข้าแบบทดสอบหมวดนั้นได้ ไม่ต้องกดปุ่มอย่างเดียว
  view.querySelectorAll('.qcard').forEach((card) => {
    card.style.cursor = 'pointer';
    card.addEventListener('click', (e) => {
      if (e.target.closest('a')) return;
      location.hash = `#/quiz/${card.dataset.cat}`;
    });
  });
}

/* ================= เรียนรู้ ================= */
function renderLearn(catId, index) {
  const cat = catById(catId);
  if (!cat) return renderLearnList();
  index = Math.max(0, Math.min(cat.words.length - 1, Number(index) || 0));
  const item = cat.words[index], word = item.word, n = cat.words.length;
  let best = 0, passed = false;

  view.innerHTML = `
  <section class="learn wrap">
    <div class="crumbs"><a class="pill" href="#/learn">${I.back}${esc(cat.title)}</a><span class="sub">คำที่ ${index + 1} จาก ${n}</span></div>
    <div class="word-row">
      <h1 class="big-word">${esc(word)}</h1>
      <nav class="word-chips" aria-label="คำในหมวดนี้">${cat.words.map((w, i) => `<a class="chip ${i === index ? 'cur' : isLearned(cat.id, w.word) ? 'done' : 'todo'}" data-i="${i}" href="#/learn/${cat.id}/${i}">${esc(w.word)}</a>`).join('')}</nav>
    </div>
    <div class="two">
      <div class="card panel clip">
        <div class="panel-head"><h3>ดูท่า</h3><button class="btn s sm" id="replay" ${item.clip ? '' : 'disabled'}>${I.replay} ดูอีกรอบ</button></div>
        <div class="media" id="clip">${item.clip
          ? `<video src="${encodeURI(item.clip)}" playsinline muted preload="auto"></video><button class="play" id="play" aria-label="เล่นคลิป">${I.play}</button><div class="vbar"><i></i></div>`
          : `${silhouette()}<div class="media-msg"><div><b>ยังไม่มีคลิปของคำนี้</b><span class="msg-t">วางไฟล์ไว้ที่ web/static/clips/${esc(word)}.mp4</span></div></div>`}</div>
      </div>
      <div class="card panel try">
        <div class="panel-head"><h3>ลองทำ</h3></div>
        <div class="media" id="cam">${viewfinder()}<div class="cam-cap" id="cap"></div></div>
      </div>
    </div>
    <div class="card result idle" id="result">
      <div class="meter">
        <div class="st" id="st">ยังไม่เริ่ม</div>
        <div class="track idle" id="track"><i style="width:0"></i><b style="left:${pct(PASS)}%"></b></div>
        <div class="hint" id="hint">เปิดกล้องแล้วทำท่าตามคลิป</div>
      </div>
      <div class="score"><div class="pct" id="pct">0<small>%</small></div><div class="lbl">ผ่านที่ ${pct(PASS)}%</div></div>
      <div class="acts">
        <button class="btn s" id="prev">ย้อนกลับ</button>
        <button class="btn p" id="next">คำต่อไป ${I.arrow}</button>
      </div>
    </div>
  </section>`;

  $('#prev').onclick = () => { location.hash = index > 0 ? `#/learn/${cat.id}/${index - 1}` : '#/learn'; };
  $('#next').onclick = () => {
    if (index < n - 1) { location.hash = `#/learn/${cat.id}/${index + 1}`; return; }
    openModal({
      icon: I.playLine, title: `ครบ ${n} คำแล้ว`,
      text: `ต่อไปเป็นแบบทดสอบ ${n} ข้อ รอบนี้ไม่มีคลิปให้ดู ทำจากที่จำได้`,
      chips: cat.words.map((w) => w.word), celebrate: learnedCount(cat) === n, // พลุเฉพาะตอนทำท่าผ่านครบทุกคำจริง
      actions: [{ label: 'ทบทวนก่อน', onClick: () => { location.hash = `#/learn/${cat.id}/0`; } },
        { label: 'เริ่มแบบทดสอบ', primary: true, arrow: true, onClick: () => { location.hash = `#/quiz/${cat.id}`; } }],
    });
  };

  // คลิปตัวอย่าง
  const clip = $('#clip video');
  if (clip) {
    const bar = $('#clip .vbar i'), play = $('#play');
    const start = () => { clip.currentTime = 0; clip.play().catch(() => {}); };
    play.onclick = start; $('#replay').onclick = start;
    clip.onplay = () => { play.hidden = true; };
    clip.onended = clip.onpause = () => { play.hidden = false; };
    clip.ontimeupdate = () => { bar.style.width = `${(clip.currentTime / (clip.duration || 1)) * 100}%`; };
    clip.onclick = () => (clip.paused ? clip.play() : clip.pause());
    clip.addEventListener('loadeddata', start, { once: true });
  }

  // กล้อง
  Camera.setTarget(word);
  requireCamera($('#cam'), (data) => {
    const r = readResult(data, word, false);
    if (r.score != null) best = Math.max(best, r.score);
    if (best >= PASS && !passed) { passed = true; markLearned(cat.id, word); }
    const s = best;
    const cls = s >= PASS ? 'ok' : s > 0 ? 'near' : 'idle';
    const label = passed ? 'ผ่านแล้ว' : r.label;
    const stCls = passed ? 'ok' : r.cls;
    Camera.color = stCls === 'near' ? '#E8875B' : '#F2B84B';
    setViewfinder(data, stCls);
    $('#cap').textContent = passed || r.cls !== 'near' ? r.cap : r.hint;
    $('#st').className = `st ${stCls}`; $('#st').textContent = label;
    $('#hint').textContent = passed ? 'ทำได้ดี ไปคำต่อไปได้เลย' : r.hint;
    $('#result').className = `card result ${cls}`;
    $('#track').className = `track ${cls}`; $('#track i').style.width = `${s * 100}%`;
    Fx.number($('#pct'), pct(s));
  });
}

/* ================= แบบทดสอบ ================= */
function shuffle(a) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function renderQuiz(catId) {
  const cat = catById(catId);
  if (!cat) return renderQuizList();
  const words = shuffle(cat.words.map((w) => w.word));
  const n = words.length;
  const results = [];
  let q = 0, best = 0, locked = false;

  view.innerHTML = `
  <section class="learn qz wrap">
    <div class="crumbs"><a class="pill" href="#/quiz">${I.back}${esc(cat.title)}</a><span class="sub">แบบทดสอบ</span></div>
    <div class="word-row">
      <h1 class="big-word" id="qnum"></h1>
      <div class="seg" id="seg" aria-label="ความคืบหน้า">${words.map(() => '<i></i>').join('')}</div>
    </div>
    <div class="two">
      <div class="card panel clip qpanel">
        <div class="panel-head"><h3>คำถาม</h3></div>
        <div class="media qbox"><div class="quiz-q"><span class="qlabel">ทำท่าที่ตอบคำถามนี้</span><div class="quiz-word" id="qword"></div><div class="qans" id="qans"></div></div></div>
      </div>
      <div class="card panel try">
        <div class="panel-head"><h3>ลองทำ</h3></div>
        <div class="media" id="cam">${viewfinder()}<div class="cam-cap" id="cap"></div></div>
      </div>
    </div>
    <div class="card result idle" id="qstatus">
      <div class="meter">
        <div class="st" id="st">ยังไม่เริ่ม</div>
        <div class="track idle" id="track"><i style="width:0"></i><b style="left:${pct(PASS)}%"></b></div>
        <div class="hint" id="hint">เปิดกล้องแล้วทำท่าจากที่จำได้</div>
      </div>
      <div class="score"><div class="pct" id="pct">0<small>%</small></div><div class="lbl">ผ่านที่ ${pct(PASS)}%</div></div>
      <div class="acts"><button class="btn s" id="skip">ข้ามข้อนี้</button></div>
    </div>
  </section>`;

  const show = () => {
    best = 0; locked = false;
    $('#qnum').textContent = `ข้อ ${q + 1} จาก ${n}`;
    $('#qword').textContent = questionOf(words[q]);
    $('#qans').textContent = ''; $('#qans').className = 'qans';
    view.querySelectorAll('#seg i').forEach((el, i) => { el.className = i < q ? (results[i] ? 'done' : 'miss') : i === q ? 'cur' : ''; });
    $('#st').className = 'st'; $('#st').textContent = Camera.stream ? 'กำลังดูท่า…' : 'ยังไม่เริ่ม';
    $('#hint').textContent = 'ทำท่าแล้วค้างไว้ราว 2 วินาที';
    $('#qstatus').className = 'card result idle';
    Fx.number($('#pct'), 0);
    $('#track').className = 'track idle'; $('#track i').style.width = '0';
    Camera.setTarget(words[q]);
  };
  const answer = (ok) => {
    if (locked) return;
    locked = true;
    results[q] = ok;
    $('#qans').innerHTML = `คำตอบ: <b>${esc(words[q])}</b>`; $('#qans').className = `qans show ${ok ? 'ok' : 'miss'}`;
    if (ok) {
      $('#st').className = 'st ok'; $('#st').textContent = 'ถูกต้อง';
      $('#hint').textContent = q < n - 1 ? 'ไปข้อต่อไป…' : 'ครบทุกข้อแล้ว';
    }
    setTimeout(() => { if (!view.contains($('#qword'))) return; q++; q < n ? show() : finish(); }, ok ? 1400 : 1100);
  };
  const finish = () => {
    Camera.detach();
    const correct = results.filter(Boolean).length;
    const score = correct / n;
    const passed = score >= PASS;
    const prev = progress.quiz[cat.id] || {};
    // หมวดที่เคยผ่านแล้ว ทำซ้ำได้คะแนนน้อยกว่าเดิม ให้เก็บผลเดิมไว้ ไม่งั้นการ์ดจะขึ้น "ผ่านแล้ว" คู่กับ "ถูก 0 จาก n ข้อ"
    if (!(prev.passed && score < prev.last)) progress.quiz[cat.id] = { last: score, correct, total: n, passed: prev.passed || passed };
    store.save(progress);
    view.querySelectorAll('#seg i').forEach((el, i) => { el.className = results[i] ? 'done' : 'miss'; });
    const nxt = nextCat(cat.id);
    if (passed) {
      openModal({
        icon: I.check, title: `ผ่านหมวด${cat.title}แล้ว`, celebrate: correct === n, // พลุเฉพาะตอนทำถูกครบทุกข้อ ไม่ได้กดข้าม
        text: `ถูก ${correct} จาก ${n} ข้อ` + (nxt ? ` หมวดต่อไปคือ ${nxt.title}` : ' ครบทุกหมวดแล้ว เก่งมาก'),
        actions: [{ label: 'กลับหน้าแรก', onClick: () => { location.hash = '#/'; } },
          nxt ? { label: 'ไปหมวดต่อไป', primary: true, arrow: true, onClick: () => { location.hash = `#/learn/${nxt.id}/0`; } }
            : { label: 'ทำอีกครั้ง', primary: true, onClick: () => renderQuiz(cat.id) }],
      });
    } else {
      openModal({
        icon: I.retry, title: `ยังไม่ผ่านหมวด${cat.title}`,
        text: `ได้ ${pct(score)}% (ถูก ${correct} จาก ${n} ข้อ) ต้องได้ ${pct(PASS)}% ขึ้นไปถึงจะผ่าน ลองทบทวนแล้วทำใหม่`,
        actions: [{ label: 'ทบทวนก่อน', onClick: () => { location.hash = `#/learn/${cat.id}/0`; } },
          { label: 'ทำอีกครั้ง', primary: true, onClick: () => renderQuiz(cat.id) }],
      });
    }
  };
  $('#skip').onclick = () => answer(false);
  show();

  requireCamera($('#cam'), (data) => {
    if (locked) return;
    const r = readResult(data, words[q], true);
    if (r.score != null) best = Math.max(best, r.score);
    const s = best;
    const cls = s >= PASS ? 'ok' : s > 0 ? 'near' : 'idle';
    Camera.color = r.cls === 'near' ? '#E8875B' : '#F2B84B';
    setViewfinder(data, r.cls);
    $('#cap').textContent = r.cap;
    $('#st').className = `st ${r.cls}`; $('#st').textContent = r.label;
    $('#hint').textContent = r.hint;
    $('#qstatus').className = `card result ${cls}`;
    Fx.number($('#pct'), pct(s));
    $('#track').className = `track ${cls}`; $('#track i').style.width = `${s * 100}%`;
    if (best >= PASS) answer(true);
  });
}

/* ================= เส้นทาง ================= */
function route() {
  if (!DATA) return;
  closeModal();
  Camera.detach();
  const [page, a, b] = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  document.querySelectorAll('[data-nav]').forEach((el) => el.classList.toggle('on', el.dataset.nav === (page || 'home')));
  const home = !page;
  document.body.classList.toggle('fit', !home);
  window.scrollTo(0, 0); view.scrollTop = 0;
  if (page === 'learn') a ? renderLearn(a, b) : renderLearnList();
  else if (page === 'quiz') a ? renderQuiz(a) : renderQuizList();
  else renderHome();
  Fx.reveal(view, REVEAL);
}
const REVEAL = '.hero-text h1 span, .hero .cta, .hero .media, .list-head, .tabs, .grid2 > *, .crumbs, .word-row, .two > *, .result';
window.addEventListener('hashchange', route);

fetch('/api/words').then((r) => r.json()).then((d) => { DATA = d; PASS = d.passScore || PASS; route(); }).catch(() => {
  view.innerHTML = `<section class="list wrap"><div class="list-head"><h1>ยังต่อเซิร์ฟเวอร์ไม่ได้</h1></div>
    <p class="muted">เปิดเว็บนี้ผ่าน server.py แล้วเข้า http://127.0.0.1:8000 (ดูวิธีใน web/README.md)</p></section>`;
});
