import { vocabulary, progress } from '../state.js';
import { view, esc, pct, I } from '../ui.js';
import { Camera } from '../camera.js';

/* ================= เลือกหมวดเรียน ================= */
export function renderLearnList() {
  Camera.stop();
  view.innerHTML = `
  <section class="list wrap">
    <div class="list-head"><h1>เลือกหมวดเรียน</h1><span>${vocabulary.categories.length} หมวด · ${vocabulary.totalWords()} คำ</span></div>
    <div class="grid2 lgrid">${vocabulary.categories.map((c) => {
      const n = c.words.length, done = progress.learnedCount(c), passed = progress.quizState(c) === 'pass';
      const state = passed ? 'ผ่านแล้ว' : done ? `${done}/${n}` : 'ยังไม่เริ่ม';
      return `<article class="card lcard${passed ? ' done' : ''}">
        <div class="lcard-head"><h2><a href="#/learn/${c.id}/${progress.firstUnlearned(c)}">${esc(c.title)}</a></h2><span>${n} คำ</span></div>
        <div class="chips">${c.words.map((w, i) => `<a class="chip ${progress.isLearned(c.id, w.word) ? 'done' : 'todo'}" href="#/learn/${c.id}/${i}">${esc(w.word)}</a>`).join('')}</div>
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
      const c = vocabulary.categories[i];
      location.hash = `#/learn/${c.id}/${progress.firstUnlearned(c)}`;
    });
  });
  fitChips(); document.fonts?.ready.then(fitChips);
}

/* การ์ดหมวดเรียน: ถ้าชิปคำล้นการ์ด ให้ซ่อนคำท้าย ๆ แล้วแสดง "+N" แทนการตัดครึ่งแถว */
export function fitChips() {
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
export let fitTimer = 0;
window.addEventListener('resize', () => { clearTimeout(fitTimer); fitTimer = setTimeout(fitChips, 80); });

/* ================= เลือกหมวดทดสอบ ================= */
export let quizFilter = 'all';
export function renderQuizList() {
  Camera.stop();
  const order = { fail: 0, todo: 1, pass: 2 };
  const cats = vocabulary.categories.map((c, i) => ({ c, i, s: progress.quizState(c) })).sort((a, b) => order[a.s] - order[b.s] || a.i - b.i);
  const count = (s) => cats.filter((x) => x.s === s).length;
  const shown = cats.filter((x) => quizFilter === 'all' || x.s === quizFilter);
  const tabs = [['all', 'ทั้งหมด', cats.length], ['todo', 'ยังไม่ทำ', count('todo')], ['fail', 'ไม่ผ่าน', count('fail')], ['pass', 'ผ่านแล้ว', count('pass')]];
  view.innerHTML = `
  <section class="list wrap">
    <div class="list-head"><h1>เลือกหมวดทดสอบ</h1><span>ผ่านแล้ว ${count('pass')} จาก ${cats.length} หมวด</span></div>
    <div class="tabs" role="tablist">${tabs.map(([k, label, n]) => `<button role="tab" class="${k}${quizFilter === k ? ' on' : ''}" data-f="${k}" aria-selected="${quizFilter === k}">${label} <b>${n}</b></button>`).join('')}</div>
    <div class="grid2 qgrid">${shown.length ? shown.map(({ c, s }) => {
      const q = progress.quizOf(c), n = c.words.length;
      const badge = { todo: 'ยังไม่ทำ', fail: 'ไม่ผ่าน', pass: 'ผ่านแล้ว' }[s];
      const text = s === 'todo' ? 'ยังไม่เคยทำแบบทดสอบหมวดนี้'
        : s === 'fail' ? `ล่าสุดได้ ${pct(q.last)}% ต้องได้ ${pct(vocabulary.passScore)}% ขึ้นไปถึงจะผ่าน`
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
