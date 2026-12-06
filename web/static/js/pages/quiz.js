import { startQuizSession, nextQuizQuestion } from '../api.js';
import { vocabulary, progress, QuizAttempt } from '../state.js';
import { view, $, esc, pct, I, viewfinder, openModal, passFlash } from '../ui.js';
import { Camera, readResult, setViewfinder } from '../camera.js';
import { renderQuizList } from './lists.js';

export async function renderQuiz(catId) {
  const cat = vocabulary.find(catId);
  if (!cat) return renderQuizList();

  // เริ่ม QuizSession ฝั่ง Backend OOP
  try {
    await startQuizSession(cat.categoryId);
  } catch (err) {
    console.warn('Start quiz session failed:', err);
  }

  const words = cat.words.map((w) => w.word);
  const attempt = new QuizAttempt(words);
  const n = attempt.total;
  const { passScore } = vocabulary;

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
        <div class="track idle" id="track"><i style="width:0"></i><b style="left:${pct(passScore)}%"></b></div>
        <div class="hint" id="hint">เปิดกล้องแล้วทำท่าจากที่จำได้</div>
      </div>
      <div class="score"><div class="pct" id="pct">0<small>%</small></div><div class="lbl">ผ่านที่ ${pct(passScore)}%</div></div>
      <div class="acts"><button class="btn s" id="skip">ข้ามข้อนี้</button></div>
    </div>
  </section>`;

  const question = $('#qword');
  const show = () => {
    $('#qnum').textContent = `ข้อ ${attempt.index + 1} จาก ${n}`;
    question.textContent = attempt.word;
    $('#qans').textContent = ''; $('#qans').className = 'qans';
    view.querySelectorAll('#seg i').forEach((el, i) => {
      el.className = i < attempt.index ? (attempt.isCorrect(i) ? 'done' : 'miss') : i === attempt.index ? 'cur' : '';
    });
    $('#st').className = 'st'; $('#st').textContent = Camera.isOpen ? 'กำลังดูท่า…' : 'ยังไม่เริ่ม';
    $('#hint').textContent = 'ทำท่าให้ครบในราว 2 วินาที';
    $('#cap').textContent = '';
    setViewfinder(null);
    $('#qstatus').className = 'card result idle';
    Fx.number($('#pct'), 0, { ms: 0 });
    $('#track').className = 'track idle'; $('#track i').style.width = '0';
    Camera.setMode('quiz');
    Camera.setTarget(attempt.word);
  };

  const answer = (ok) => {
    if (!attempt.answer(ok)) return;
    $('#qans').innerHTML = ok ? '<b>ถูกต้อง</b>' : '<b>ข้ามข้อนี้</b>'; $('#qans').className = `qans show ${ok ? 'ok' : 'miss'}`;
    if (ok) {
      $('#st').className = 'st ok'; $('#st').textContent = 'ถูกต้อง';
      passFlash($('#cam'), 'ถูกต้อง');
      $('#hint').textContent = attempt.index < n - 1 ? 'ไปข้อต่อไป…' : 'ครบทุกข้อแล้ว';
    }
    setTimeout(async () => {
      if (!view.contains(question)) return;
      try { await nextQuizQuestion(); } catch {}
      if (attempt.advance()) show();
      else finish();
    }, ok ? 1400 : 1100);
  };

  const finish = () => {
    Camera.stop();
    const correct = attempt.correct;
    const { score, passed } = progress.recordQuiz(cat, correct, n, passScore);
    view.querySelectorAll('#seg i').forEach((el, i) => { el.className = attempt.isCorrect(i) ? 'done' : 'miss'; });
    const nxt = vocabulary.next(cat.id);
    if (passed) {
      openModal({
        icon: I.check, title: `ผ่านหมวด${cat.title}แล้ว!`, celebrate: true,
        text: `ได้ ${pct(score)}% (ถูก ${correct} จาก ${n} ข้อ)` + (nxt ? ` หมวดต่อไปคือ ${nxt.title}` : ' ครบทุกหมวดแล้ว เก่งมาก'),
        actions: [{ label: 'กลับหน้าแรก', onClick: () => { location.hash = '#/'; } },
          nxt ? { label: 'ไปหมวดต่อไป', primary: true, arrow: true, onClick: () => { location.hash = `#/learn/${nxt.id}/0`; } }
            : { label: 'ทำอีกครั้ง', primary: true, onClick: () => renderQuiz(cat.id) }],
      });
    } else {
      openModal({
        icon: I.retry, title: `ยังไม่ผ่านหมวด${cat.title}`,
        text: `ได้ ${pct(score)}% (ถูก ${correct} จาก ${n} ข้อ) ต้องได้ ${pct(passScore)}% ขึ้นไปถึงจะผ่าน ลองทบทวนแล้วทำใหม่`,
        actions: [{ label: 'ทบทวนก่อน', onClick: () => { location.hash = '#/learn'; } },
          { label: 'ทำอีกครั้ง', primary: true, onClick: () => renderQuiz(cat.id) }],
      });
    }
  };

  $('#skip').onclick = () => answer(false);
  show();

  Camera.require($('#cam'), (data) => {
    if (attempt.locked) return;
    const r = readResult(data, true);
    const s = r.score ?? 0;
    Camera.setOverlayColor(r.cls === 'near' ? '#E8875B' : '#F2B84B');
    setViewfinder(data, r.cls);
    $('#cap').textContent = r.cap;
    $('#st').className = `st ${r.cls}`; $('#st').textContent = r.label;
    $('#hint').textContent = r.hint;
    $('#qstatus').className = `card result ${r.cls}`;
    Fx.number($('#pct'), pct(s));
    $('#track').className = `track ${r.cls}`; $('#track i').style.width = `${s * 100}%`;
    if (data.status === 'PASSED' || s >= passScore) answer(true);
  });
}