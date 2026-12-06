import { PASS, store, progress, catById, nextCat } from '../state.js';
import { view, $, esc, pct, I, viewfinder, openModal } from '../ui.js';
import { Camera, requireCamera, readResult, setViewfinder } from '../camera.js';
import { renderQuizList } from './lists.js';

/* ================= แบบทดสอบ ================= */
export function shuffle(a) { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
export function renderQuiz(catId) {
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
        <div class="media qbox"><div class="quiz-q"><span class="qlabel">ทำท่าของคำนี้</span><div class="quiz-word" id="qword"></div><div class="qans" id="qans"></div></div></div>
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
    $('#qword').textContent = words[q];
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
    $('#qans').innerHTML = ok ? '<b>ถูกต้อง</b>' : '<b>ข้ามข้อนี้</b>'; $('#qans').className = `qans show ${ok ? 'ok' : 'miss'}`;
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
