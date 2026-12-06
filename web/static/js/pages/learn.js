import { startLearningSession, nextLearningWord } from '../api.js';
import { vocabulary, progress } from '../state.js';
import { view, $, esc, pct, I, silhouette, viewfinder, openModal } from '../ui.js';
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
    openModal({
      icon: I.playLine, title: `ครบ ${n} คำแล้ว`,
      text: `ต่อไปเป็นแบบทดสอบ ${n} ข้อ รอบนี้ไม่มีคลิปให้ดู ทำจากที่จำได้`,
      chips: cat.words.map((w) => w.word), celebrate: progress.learnedCount(cat) === n,
      actions: [{ label: 'ทบทวนก่อน', onClick: () => { location.hash = `#/learn/${cat.id}/0`; } },
        { label: 'เริ่มแบบทดสอบ', primary: true, arrow: true, onClick: () => { location.hash = `#/quiz/${cat.id}`; } }],
    });
  };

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

  Camera.setMode('learn');
  Camera.setTarget(word);
  Camera.require($('#cam'), (data) => {
    const r = readResult(data, false);
    const s = r.score ?? 0;
    if ((data.isPass || s >= passScore) && !passed) {
      passed = true;
      progress.markLearned(cat.id, word);
    }
    Camera.setOverlayColor(r.cls === 'near' ? '#E8875B' : '#F2B84B');
    setViewfinder(data, r.cls);
    $('#cap').textContent = r.cap;
    $('#st').className = `st ${r.cls}`; $('#st').textContent = r.label;
    $('#hint').textContent = r.hint;
    $('#result').className = `card result ${r.cls}`;
    $('#track').className = `track ${r.cls}`; $('#track i').style.width = `${s * 100}%`;
    Fx.number($('#pct'), pct(s));
  });
}