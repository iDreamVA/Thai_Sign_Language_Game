import { startLearningSession, nextLearningWord } from '../api.js';
import { vocabulary, progress } from '../state.js';
import { view, $, esc, pct, I, silhouette, viewfinder, openModal, modalEl } from '../ui.js';
import { Camera, readResult, setViewfinder } from '../camera.js';
import { renderLearnList } from './lists.js';

let activeLearnCatId = null;
let activeLearnIndex = -1;

async function syncLearningSession(catId, targetIndex) {
  if (activeLearnCatId !== catId || targetIndex < activeLearnIndex) {
    await startLearningSession(catId);
    activeLearnCatId = catId;
    activeLearnIndex = 0;
  }
  while (activeLearnIndex < targetIndex) {
    await nextLearningWord();
    activeLearnIndex += 1;
  }
}


/* ================= เรียนรู้ ================= */
let loopClip = false; // ปุ่มวนซ้ำ: ค่าเริ่มต้นเล่นครั้งเดียว จำค่าไว้ตอนเปลี่ยนคำ (รีเฟรชแล้วกลับเป็นครั้งเดียว)
let replayClip = null; // ฟังก์ชันเล่นคลิปของหน้าที่เปิดอยู่ ให้ปุ่ม Space เรียก

// Space = ดูคลิปอีกรอบ (เฉพาะหน้าเรียนที่มีคลิป และไม่มีกล่องข้อความเปิดอยู่)
const spaceKey = (e) => e.code === 'Space' && replayClip && document.contains($('#clip video'))
  && modalEl.hidden && !/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && !e.target.isContentEditable;
document.addEventListener('keydown', (e) => { if (!spaceKey(e)) return; e.preventDefault(); if (!e.repeat) replayClip(); });
document.addEventListener('keyup', (e) => { if (spaceKey(e)) e.preventDefault(); }); // กันปุ่มที่โฟกัสอยู่ถูกกดไปด้วย

export async function renderLearn(catId, index) {
  const cat = vocabulary.find(catId);
  if (!cat) return renderLearnList();
  index = Math.max(0, Math.min(cat.words.length - 1, Number(index) || 0));
  const item = cat.words[index], word = item.word, n = cat.words.length;
  const { passScore } = vocabulary;
  let passed = progress.isLearned(cat.id, word);

  // เชื่อม LearningSession ฝั่ง Backend OOP
  try {
    await syncLearningSession(cat.categoryId, index);
  } catch (err) {
    console.warn('Start learning session failed:', err);
  }

  view.innerHTML = `
  <section class="learn wrap">
    <div class="crumbs"><a class="pill" href="#/learn">${I.back}${esc(cat.title)}</a><span class="sub">คำที่ ${index + 1} จาก ${n}</span></div>
    <div class="word-row">
      <h1 class="big-word">${esc(word)}</h1>
      <nav class="word-chips" aria-label="คำในหมวดนี้">${cat.words.map((w, i) => `<a class="chip ${i === index ? 'cur' : progress.isLearned(cat.id, w.word) ? 'done' : 'todo'}" data-i="${i}" href="#/learn/${cat.id}/${i}">${esc(w.word)}</a>`).join('')}</nav>
    </div>
    <div class="two">
      <div class="card panel clip">
        <div class="panel-head"><h3>ดูท่า</h3><div class="clip-ctrl">
          <button class="btn s sm tgl" id="loop" aria-pressed="${loopClip}" title="เล่นคลิปวนซ้ำไปเรื่อย ๆ" ${item.clip ? '' : 'disabled'}>${I.loop} วนซ้ำ</button>
          <button class="btn s sm" id="replay" title="ดูอีกรอบ (กด Space)" ${item.clip ? '' : 'disabled'}>${I.replay} ดูอีกรอบ <kbd>Space</kbd></button></div></div>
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
        <div class="track idle" id="track"><i style="width:0"></i><b style="left:${pct(passScore)}%"></b></div>
        <div class="hint" id="hint">เปิดกล้องแล้วทำท่าตามคลิป</div>
      </div>
      <div class="score"><div class="pct" id="pct">0<small>%</small></div><div class="lbl">ผ่านที่ ${pct(passScore)}%</div></div>
      <div class="acts">
        <button class="btn s" id="prev">ย้อนกลับ</button>
        <button class="btn p" id="next">คำต่อไป ${I.arrow}</button>
      </div>
    </div>
  </section>`;

  $('#prev').onclick = () => { location.hash = index > 0 ? `#/learn/${cat.id}/${index - 1}` : '#/learn'; };
  $('#next').onclick = () => {
    if (index < n - 1) { location.hash = `#/learn/${cat.id}/${index + 1}`; return; }
    activeLearnCatId = null;
    const left = cat.words.filter((w) => !progress.isLearned(cat.id, w.word));
    if (left.length === 0) {
      // ผ่านครบทุกคำจริง: ชวนไปทำแบบทดสอบ
      openModal({
        icon: I.check, title: `ครบ ${n} คำแล้ว`, celebrate: true,
        text: `ต่อไปเป็นแบบทดสอบ ${n} ข้อ รอบนี้ไม่มีคลิปให้ดู ทำจากที่จำได้`,
        chips: cat.words.map((w) => w.word),
        actions: [{ label: 'ทบทวนก่อน', onClick: () => { location.hash = '#/learn'; } },
          { label: 'เริ่มแบบทดสอบ', primary: true, arrow: true, onClick: () => { location.hash = `#/quiz/${cat.id}`; } }],
      });
      return;
    }
    // ยังผ่านไม่ครบ: บอกว่าเหลือคำไหน แล้วพาไปทำคำแรกที่ยังไม่ผ่าน (หรือจะข้ามไปแบบทดสอบก็ได้)
    const first = cat.words.indexOf(left[0]);
    openModal({
      icon: I.playLine, title: `ยังเหลืออีก ${left.length} คำ`,
      text: `ผ่านแล้ว ${n - left.length} จาก ${n} คำ คำที่ยังไม่ผ่านคือ`,
      chips: left.map((w) => w.word),
      actions: [{ label: 'เริ่มแบบทดสอบเลย', onClick: () => { location.hash = `#/quiz/${cat.id}`; } },
        first === index ? { label: 'ทำคำนี้ต่อ', primary: true } // คำที่ค้างคือคำนี้เอง: อยู่หน้านี้ต่อ
          : { label: 'ไปทำคำที่เหลือ', primary: true, arrow: true, onClick: () => { location.hash = `#/learn/${cat.id}/${first}`; } }],
    });
  };

  const clip = $('#clip video');
  replayClip = null;
  if (clip) {
    const bar = $('#clip .vbar i'), play = $('#play');
    const start = () => { clip.currentTime = 0; clip.play().catch(() => {}); };
    play.onclick = start; $('#replay').onclick = start; replayClip = start;
    const loopBtn = $('#loop');
    clip.loop = loopClip;
    loopBtn.onclick = () => {
      loopClip = clip.loop = !loopClip;
      loopBtn.setAttribute('aria-pressed', loopClip);
      if (loopClip && (clip.paused || clip.ended)) start();
    };
    clip.onplay = () => { play.hidden = true; };
    clip.onended = clip.onpause = () => { play.hidden = false; };
    clip.ontimeupdate = () => { bar.style.width = `${(clip.currentTime / (clip.duration || 1)) * 100}%`; };
    clip.onclick = () => (clip.paused ? clip.play() : clip.pause());
    clip.addEventListener('loadeddata', start, { once: true });
  }

  // ทำท่าผ่าน: ขึ้น toast ใต้กล้อง นับ 5 วิแล้วไปต่อเอง ถ้าไม่กดอะไร (มีปุ่มอยู่คำนี้)
  // คำที่ผ่านแล้วแถบคะแนนยังขยับตามท่าได้ แต่ป้ายจะขึ้นว่าผ่านแล้ว กดไปต่อได้โดยไม่ต้องทำซ้ำ
  const AUTO_NEXT = 5;
  const passToast = (s) => {
    const cam = $('#cam');
    cam.querySelector('.pass-toast')?.remove();
    const el = document.createElement('div');
    el.className = 'pass-toast';
    el.setAttribute('role', 'status');
    el.innerHTML = `<span class="pt-icon">${I.check}</span>
      <div class="pt-text"><b>ผ่านแล้ว! ${pct(s)}%</b><span id="pt-count"></span></div>
      <button class="btn s sm" id="pt-stay">อยู่คำนี้</button>`;
    cam.appendChild(el);
    let left = AUTO_NEXT, timer;
    const label = () => { $('#pt-count').textContent = `ไปต่อใน ${left} วิ`; };
    const stop = () => { clearInterval(timer); el.classList.add('stay'); $('#pt-count').textContent = 'อยู่คำนี้ต่อ'; setTimeout(() => el.remove(), 1500); };
    const go = () => { clearInterval(timer); el.remove(); $('#next').click(); };
    label();
    timer = setInterval(() => {
      if (!document.contains(el)) return clearInterval(timer); // เปลี่ยนหน้าไปแล้ว
      if (!modalEl.hidden) return; // มีกล่องข้อความเปิดอยู่: หยุดนับไว้ก่อน
      left -= 1;
      if (left <= 0) go(); else label();
    }, 1000);
    $('#pt-stay').onclick = stop;
    Fx.fireworks();
  };
  const showPassed = () => {
    $('#st').className = 'st ok'; $('#st').textContent = 'ผ่านแล้ว';
    $('#hint').textContent = 'ผ่านแล้ว ไม่ต้องทำซ้ำ กดคำต่อไปได้เลย';
  };
  if (passed) showPassed();

  // กล้อง
  Camera.setMode('learn');
  Camera.setTarget(word);
  Camera.require($('#cam'), (data) => {
    const r = readResult(data, false);
    const s = r.score ?? 0;
    Camera.setOverlayColor(r.cls === 'near' ? '#E8875B' : '#F2B84B');
    setViewfinder(data, r.cls);
    $('#cap').textContent = r.cap;
    $('#result').className = `card result ${r.cls}`;
    $('#track').className = `track ${r.cls}`; $('#track i').style.width = `${s * 100}%`;
    Fx.number($('#pct'), pct(s));
    if ((data.isPass || s >= passScore) && !passed) { passed = true; progress.markLearned(cat.id, word); passToast(s); }
    if (passed) return showPassed();
    $('#st').className = `st ${r.cls}`; $('#st').textContent = r.label;
    $('#hint').textContent = r.hint;
  });
}