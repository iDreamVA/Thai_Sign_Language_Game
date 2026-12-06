/* โหมดทดสอบ (mock) ของเว็บฝึกภาษามือไทย
   เปิดผ่าน mock.html เท่านั้น เวอร์ชันจริง (index.html) ไม่ได้ใช้ไฟล์นี้
   - ไม่ใช้กล้องจริงและโมเดลจริง: ภาพกล้องเป็นภาพจำลอง และผลทำนายมาจากปุ่มในแผงทดสอบ
   - ความคืบหน้าเก็บแยกจากเวอร์ชันจริง (คีย์ขึ้นต้นด้วย "mock:") จึงไม่ปนกัน
   - ไม่ต้องใช้ server.py ก็ได้ เพราะมีรายการคำฝังไว้ในไฟล์นี้
   - จำลอง API ชุด OOP (/api/categories, /api/learn/*, /api/quiz/*) ในรูปแบบเดียวกับ backend/sessions.py */
(() => {
  const WORDS = {"categories":[{"id":"greetings","title":"ทักทายและมารยาท","words":[{"word":"สวัสดี","clip":null},{"word":"สบายดี","clip":null},{"word":"ขอบคุณ","clip":null},{"word":"ขอโทษ","clip":null}]},{"id":"questions","title":"คำถามในบทสนทนา","words":[{"word":"ทำไม","clip":null},{"word":"ที่ไหน","clip":null},{"word":"อะไร","clip":null}]},{"id":"family","title":"แนะนำตัวและครอบครัว","words":[{"word":"ฉัน","clip":null},{"word":"คุณ","clip":null},{"word":"ชื่อ","clip":null},{"word":"น้อง","clip":null},{"word":"พี่","clip":null},{"word":"ยาย","clip":null},{"word":"แฟน","clip":null},{"word":"แม่","clip":null},{"word":"แมว","clip":null}]},{"id":"daily","title":"กิจกรรมในชีวิตประจำวัน","words":[{"word":"กิน","clip":null},{"word":"ทำงาน","clip":null},{"word":"เที่ยว","clip":null},{"word":"เรียน","clip":null},{"word":"ไป","clip":null},{"word":"อยู่บ้าน","clip":null}]},{"id":"feelings","title":"ความรู้สึกและอาการทางกาย","words":[{"word":"ดี","clip":null},{"word":"ชอบ","clip":null},{"word":"ง่วง","clip":null},{"word":"กลัว","clip":null},{"word":"เหงา","clip":null},{"word":"เหนื่อย","clip":null},{"word":"ร้อน","clip":null},{"word":"โกรธ","clip":null}]},{"id":"places","title":"สถานที่รอบตัว","words":[{"word":"กรุงเทพ","clip":null},{"word":"ตลาด","clip":null},{"word":"บ้าน","clip":null},{"word":"โรงเรียน","clip":null}]},{"id":"time","title":"วันและเวลา","words":[{"word":"วันนี้","clip":null},{"word":"พรุ่งนี้","clip":null},{"word":"เช้า","clip":null},{"word":"วันหยุด","clip":null}]},{"id":"life","title":"ชีวิตและความสัมพันธ์","words":[{"word":"เกิด","clip":null},{"word":"แต่งงาน","clip":null},{"word":"โสด","clip":null},{"word":"ด้วยกัน","clip":null}]},{"id":"food","title":"อาหารในชีวิตประจำวัน","words":[{"word":"ข้าว","clip":null},{"word":"ไข่","clip":null},{"word":"ขนมปัง","clip":null}]},{"id":"communication","title":"ภาษามือและการสื่อสาร","words":[{"word":"ภาษามือ","clip":null},{"word":"หูหนวก","clip":null},{"word":"ถาม","clip":null},{"word":"เรียก","clip":null},{"word":"อย่า","clip":null}]}],"passScore":0.5,"windowSeconds":2.0};

  /* ---------- แยกความคืบหน้าออกจากเวอร์ชันจริง ---------- */
  const ls = window.localStorage;
  const getItem = ls.getItem.bind(ls), setItem = ls.setItem.bind(ls), removeItem = ls.removeItem.bind(ls);
  Storage.prototype.getItem = function (k) { return getItem('mock:' + k); };
  Storage.prototype.setItem = function (k, v) { return setItem('mock:' + k, v); };
  Storage.prototype.removeItem = function (k) { return removeItem('mock:' + k); };

  /* ---------- สถานะจำลอง ---------- */
  const M = { mode: 'idle', since: performance.now() };
  const MODES = {
    idle: 'ไม่มีมือ',
    pass: 'ทำท่าถูก',
    near: 'ใกล้แล้ว',
    wrong: 'ทำท่าผิด',
  };
  const setMode = (m) => { M.mode = m; M.since = performance.now(); paint(); };

  // มือจำลอง 21 จุด (สัดส่วนของภาพ)
  const HAND = [[0,.42],[-.05,.36],[-.09,.3],[-.12,.25],[-.15,.2],[-.04,.24],[-.05,.16],[-.055,.11],[-.06,.06],[0,.23],[0,.14],[0,.08],[0,.03],[.04,.24],[.045,.16],[.05,.11],[.055,.07],[.075,.27],[.085,.21],[.09,.17],[.095,.13]];
  function fakeHands() {
    const t = performance.now() / 600, dx = Math.sin(t) * 0.01, dy = Math.cos(t * 1.3) * 0.01;
    return [HAND.map(([x, y]) => [+(0.62 + x + dx).toFixed(4), +(0.16 + y + dy).toFixed(4)])];
  }

  function fakeFrame(target) {
    if (M.mode === 'idle') return { hands: [], state: 'nohand', progress: 0, result: null };
    const t = (performance.now() - M.since) / 1000;
    const hands = fakeHands();
    if (t < 0.8) return { hands, state: 'collecting', progress: +(t / 0.8).toFixed(3), result: null };
    let score;
    if (M.mode === 'pass') score = Math.min(0.92, 0.25 + (t - 0.8) * 0.55);
    else if (M.mode === 'near') score = 0.33 + Math.sin(t * 2) * 0.04;
    else score = 0.06;
    return { hands, state: 'predicted', progress: 1, result: { target, score: +score.toFixed(4) } };
  }

  /* ---------- แทน API ของเซิร์ฟเวอร์ (ชุด OOP: /api/categories, /api/learn/*, /api/quiz/*) ---------- */
  // หมวดในรูปแบบเดียวกับ GET /api/categories ของ backend (id เป็นเลข 1..10 เรียงตาม WORDS)
  let wid = 0;
  const CATS = WORDS.categories.map((c, i) => ({
    categoryId: i + 1, name: c.title,
    words: c.words.map((w) => ({ wordId: ++wid, wordName: w.word, videoPath: w.clip ? '/' + w.clip : null, targetPercent: WORDS.passScore * 100 })),
  }));
  const wordInfo = (w) => (w ? { ...w } : null);
  // ProgressTracker จำลอง: เก็บ wordId ที่ผ่านแล้ว (เก็บใน localStorage แบบ mock: จึงอยู่ข้ามการรีเฟรช)
  const BP_KEY = 'backend-progress';
  const bp = (() => { try { return { learned: [], quizzed: [], ...JSON.parse(localStorage.getItem(BP_KEY)) }; } catch { return { learned: [], quizzed: [] }; } })();
  const bpSave = (kind, id) => { if (!bp[kind].includes(id)) { bp[kind].push(id); localStorage.setItem(BP_KEY, JSON.stringify(bp)); } };
  const catProgress = (c) => {
    const ids = c.words.map((w) => w.wordId);
    const learnedCount = ids.filter((i) => bp.learned.includes(i)).length, quizzedCount = ids.filter((i) => bp.quizzed.includes(i)).length;
    return { learnedWordIds: ids.filter((i) => bp.learned.includes(i)), quizzedWordIds: ids.filter((i) => bp.quizzed.includes(i)), learnedCount, quizzedCount, totalWords: ids.length, isCompleted: quizzedCount === ids.length };
  };
  // เซสชันจำลองของ LearningSession / QuizSession (backend จำด้วย IP ที่นี่จำในแท็บ)
  const S = { learn: null, quiz: null, key: null };
  const current = (sess) => sess && CATS[sess.cat - 1]?.words[sess.idx];
  const frameFor = (word) => {
    const key = word?.wordName + ':' + (S.learn?.idx ?? '') + ':' + (S.quiz?.idx ?? '');
    if (key !== S.key) { S.key = key; M.since = performance.now(); }
    return fakeFrame(word?.wordName);
  };
  const realFetch = window.fetch.bind(window);
  const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  window.fetch = async (url, opts) => {
    const u = new URL(String(url), location.href), p = u.pathname;
    let m;
    if (p.endsWith('/api/categories')) return json(CATS.map((c) => ({ ...c, progress: catProgress(c) })));
    if ((m = p.match(/\/api\/(learn|quiz)\/start\/(\d+)$/))) {
      const kind = m[1], cat = Number(m[2]);
      if (!CATS[cat - 1]) return json({ detail: 'Category not found' }, 404);
      S[kind] = { cat, idx: 0 };
      const w = wordInfo(current(S[kind]));
      return json(kind === 'learn' ? { message: 'Lesson started', currentWord: w } : { message: 'Quiz started', currentQuestion: w });
    }
    if ((m = p.match(/\/api\/(learn|quiz)\/next$/))) {
      const kind = m[1], sess = S[kind];
      if (!sess) return json({ detail: 'session not started' }, 400);
      sess.idx += 1;
      const w = current(sess);
      if (kind === 'learn') return json(w ? { isCompleted: false, currentWord: wordInfo(w) } : { isCompleted: true, message: 'เรียนครบทุกคำในหมวดแล้ว' });
      return json(w ? { isFinished: false, currentQuestion: wordInfo(w) } : { isFinished: true, message: 'Congratulation! ทำแบบทดสอบครบทุกคำแล้ว' });
    }
    if (p.endsWith('/api/learn/evaluate') || p.endsWith('/api/quiz/check')) {
      const quiz = p.endsWith('/api/quiz/check'), sess = quiz ? S.quiz : S.learn;
      if (!sess) return json({ detail: quiz ? 'Quiz session not started' : 'Learning session not started' }, 400);
      const word = current(sess);
      await new Promise((r) => setTimeout(r, 60)); // ให้เหมือนเวลารอเซิร์ฟเวอร์
      const f = frameFor(word);
      const score = f.result ? f.result.score * 100 : null;
      const base = { state: f.state, progress: f.progress, hands: f.hands, handSides: f.hands.map((_, i) => i + 1) };
      if (score != null && score >= word.targetPercent) bpSave(quiz ? 'quizzed' : 'learned', word.wordId);
      if (!quiz) return json({ wordId: word.wordId, targetWord: word.wordName, confidence: score ?? 0, ...base, isPass: score != null && score >= word.targetPercent });
      const status = score == null ? f.state.toUpperCase() : score >= word.targetPercent ? 'PASSED' : 'LOW_CONFIDENCE';
      const message = { NOHAND: 'ยกมือให้อยู่ในกรอบ', COLLECTING: 'กำลังดูท่า', PASSED: 'ถูกต้อง ผ่านเกณฑ์!', LOW_CONFIDENCE: 'กรุณาปรับท่าให้ดีขึ้น' }[status];
      return json({ wordId: word.wordId, problem: word.wordName, status, message, confidence: score ?? 0, ...base });
    }
    return realFetch(url, opts);
  };

  /* ---------- กล้องจำลอง ---------- */
  function fakeStream() {
    const c = document.createElement('canvas'); c.width = 640; c.height = 480;
    const g = c.getContext('2d');
    const stream = c.captureStream(15);
    const [track] = stream.getVideoTracks();
    (function draw() {
      if (track.readyState === 'ended') return;
      const t = performance.now() / 1000;
      g.fillStyle = '#26251f'; g.fillRect(0, 0, 640, 480);
      g.fillStyle = '#3a3830';
      g.beginPath(); g.arc(320, 170 + Math.sin(t) * 2, 62, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(320, 480, 170, 190, 0, Math.PI, 0); g.fill();
      requestAnimationFrame(draw);
    })();
    return stream;
  }
  if (!navigator.mediaDevices) navigator.mediaDevices = {};
  navigator.mediaDevices.getUserMedia = async () => fakeStream();

  /* ---------- แผงทดสอบ ---------- */
  const css = document.createElement('style');
  css.textContent = `
  .nav-spacer{display:flex!important;justify-content:flex-end;align-items:center}
  .mock-btn{height:36px;padding:0 14px;border-radius:999px;border:1px solid var(--ac-line);background:var(--ac-soft);color:var(--ac);font-size:13.5px;font-weight:600;display:inline-flex;align-items:center;gap:6px;transition:background .15s}
  .mock-btn:hover,.mock-btn.on{background:rgba(242,184,75,.22)}
  .mock{position:fixed;top:calc(var(--navh,72px) + 8px);right:16px;z-index:45;width:300px;max-width:calc(100% - 24px);background:#1C1C1A;border:1px solid var(--ac-line);border-radius:14px;box-shadow:0 16px 48px rgba(0,0,0,.55);font-size:13px;color:var(--text);padding:12px;display:flex;flex-direction:column;gap:10px;animation:pop .15s}
  .mock h4{font-size:12px;font-weight:400;color:var(--muted);margin-bottom:6px}
  .mock-row{display:flex;flex-wrap:wrap;gap:6px}
  .mock button{min-height:34px;padding:0 10px;border-radius:8px;border:1px solid var(--line2);font-size:12.5px;color:var(--text);transition:background .15s,border-color .15s}
  .mock button:hover{background:#2a2926;border-color:var(--line3)}
  .mock button.on{background:var(--ac);border-color:var(--ac);color:var(--ink);font-weight:600}
  /* ป้ายบอกว่าเป็นกล้องจำลอง: ขนาดคงที่ ไม่ขยายตามภาพ และไม่กลับซ้ายขวาตามภาพ */
  #cam:has(video)::before{content:"กล้องจำลอง (mock)";position:absolute;left:12px;top:12px;z-index:4;padding:5px 10px;border-radius:8px;background:rgba(15,15,14,.78);color:var(--ac);font-size:12.5px;font-weight:500;pointer-events:none}
  @media (max-width:639px){#cam:has(video)::before{left:8px;top:8px;font-size:11.5px;padding:4px 8px}}
  .mock .note{font-size:11.5px;color:var(--faint);line-height:1.5}
  @media (max-width:1023px), (max-width:1439px) and (orientation:portrait){.mock{--navh:64px}}
  @media (max-width:639px){.mock{--navh:58px;left:12px;right:12px;width:auto}.mock button{min-height:40px}}`;
  document.head.appendChild(css);

  // ปุ่มเปิดแผงอยู่บนแถบเมนู แผงจะลอยลงมาเฉพาะตอนเปิด ไม่บังเนื้อหา
  const btn = document.createElement('button');
  btn.className = 'mock-btn'; btn.type = 'button';
  btn.innerHTML = 'ทดสอบ <span aria-hidden="true">▾</span>';
  document.querySelector('.nav-spacer').appendChild(btn);
  const panel = document.createElement('div');
  panel.className = 'mock'; panel.hidden = true;
  document.body.appendChild(panel);
  const togglePanel = (open = panel.hidden) => { panel.hidden = !open; btn.classList.toggle('on', open); };
  btn.onclick = (e) => { e.stopPropagation(); togglePanel(); };
  document.addEventListener('click', (e) => { if (!panel.hidden && !panel.contains(e.target) && e.target !== btn) togglePanel(false); });

  function paint() {
    panel.innerHTML = `
        <div><h4>ผลของกล้องจำลอง (หน้าเรียนและแบบทดสอบ)</h4>
          <div class="mock-row">${Object.entries(MODES).map(([k, v]) => `<button data-m="${k}" class="${M.mode === k ? 'on' : ''}">${v}</button>`).join('')}</div></div>
        <div><h4>ทางลัด</h4>
          <div class="mock-row">
            <button data-a="learnAll">ผ่านทุกคำในหมวดนี้</button>
            <button data-a="seed">ตัวอย่างสถานะหมวด</button>
            <button data-a="passAll">สอบผ่านทุกหมวด</button>
            <button data-a="clear">ล้างความคืบหน้า</button>
            <button data-a="camReset">ปิดกล้องจำลอง</button>
          </div></div>
        <div class="note">"ทำท่าถูก" จะผ่านในราว 1.5 วินาทีทุกข้อจนกว่าจะเปลี่ยนโหมด · ความคืบหน้าในโหมดนี้แยกจากเวอร์ชันจริง</div>`;
    btn.firstChild.textContent = `ทดสอบ: ${MODES[M.mode]} `;
  }
  paint();

  // ตัวแปรของแอปมาจาก window.TSL (ตั้งไว้ใน js/main.js)
  const rerender = () => { if (window.TSL) TSL.route(); };
  panel.addEventListener('click', (e) => {
    const b = e.target.closest('[data-m],[data-a]');
    if (!b) return;
    if (b.dataset.m) return setMode(b.dataset.m);
    const a = b.dataset.a;
    if (!window.TSL) return;
    const { progress, vocabulary, toast, Camera } = TSL;
    togglePanel(false);
    if (a === 'clear') { localStorage.removeItem(BP_KEY); bp.learned = []; bp.quizzed = []; progress.clear(); toast('ล้างความคืบหน้าแล้ว'); return rerender(); }
    if (a === 'camReset') { localStorage.removeItem('tsl-camera-ok'); Camera.stop(); toast('ปิดกล้องแล้ว กดปุ่มเปิดกล้องเพื่อเปิดใหม่'); return rerender(); }
    if (a === 'learnAll') {
      const [page, id] = location.hash.replace(/^#\/?/, '').split('/');
      const cat = page === 'learn' || page === 'quiz' ? vocabulary.find(decodeURIComponent(id || '')) : null;
      if (!cat) return toast('เปิดหน้าเรียนของหมวดใดหมวดหนึ่งก่อน');
      cat.words.forEach((w) => progress.markLearned(cat.id, w.word));
      toast(`ผ่านครบ ${cat.words.length} คำแล้ว กด "คำต่อไป" ที่คำสุดท้ายเพื่อดูพลุ`);
      location.hash = `#/learn/${cat.id}/${cat.words.length - 1}`;
      return rerender();
    }
    if (a === 'seed') {
      const c = vocabulary.categories;
      const learned = { [c[0].id]: c[0].words.map((w) => w.word), [c[1].id]: c[1].words.slice(0, 3).map((w) => w.word) };
      const quiz = {
        [c[0].id]: { last: 1, correct: c[0].words.length, total: c[0].words.length, passed: true },
        [c[1].id]: { last: 0.375, correct: 3, total: c[1].words.length, passed: false },
      };
      progress.replace({ learned, quiz }); toast('ใส่สถานะตัวอย่างแล้ว: ผ่าน 1 หมวด ไม่ผ่าน 1 หมวด'); return rerender();
    }
    if (a === 'passAll') {
      vocabulary.categories.forEach((c) => {
        c.words.forEach((w) => progress.markLearned(c.id, w.word));
        progress.recordQuiz(c, c.words.length, c.words.length, vocabulary.passScore);
      });
      toast('สอบผ่านครบทุกหมวดแล้ว'); return rerender();
    }
  });
})();
