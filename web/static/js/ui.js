/* ของที่ใช้ร่วมกันทุกหน้า: ตัวช่วย DOM ไอคอน กล่องข้อความ และ toast */
export const view = document.getElementById('view');
export const $ = (sel, root = document) => root.querySelector(sel);
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const pct = (s) => Math.round((s || 0) * 100);

/* ================= ไอคอน ================= */
export const I = {
  flip: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18"/><path d="M8 7 3 12l5 5V7z"/><path d="M16 7l5 5-5 5V7z"/></svg>',
  arrow: '<svg class="arr" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  back: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>',
  replay: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
  play: '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>',
  playLine: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M7 4.5v15l12-7.5z"/></svg>',
  camera: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/></svg>',
  loop: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/></svg>',
  check: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
  retry: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
};
export const silhouette = () => '<svg class="sil-svg" viewBox="0 0 400 300" preserveAspectRatio="xMidYMax meet" aria-hidden="true"><circle cx="200" cy="112" r="44"/><path d="M96 300v-46c0-54 47-90 104-90s104 36 104 90v46z"/></svg>';
export const viewfinder = () => '<div class="vf" id="vf"><i class="a"></i><i class="b"></i><i class="c"></i><i class="d"></i></div>';

/* ================= กล่องข้อความ ================= */
export const modalEl = document.getElementById('modal');
export function openModal({ icon, title, text, chips = [], actions, celebrate = false }) {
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
// ป้ายใหญ่กลางกล้องตอนทำท่าผ่าน (แบบทดสอบใช้ระหว่างข้อ ไม่ต้องกดปิด)
export function passFlash(box, text = 'ผ่านแล้ว') {
  if (!box) return;
  box.querySelector('.pass-flash')?.remove();
  const el = document.createElement('div');
  el.className = 'pass-flash';
  el.innerHTML = `<div><span class="pf-icon">${I.check}</span><b>${esc(text)}</b></div>`;
  box.appendChild(el);
  setTimeout(() => el.remove(), 1500);
}
export function closeModal() { modalEl.hidden = true; }
modalEl.addEventListener('click', (e) => { if (e.target === modalEl) closeModal(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !modalEl.hidden) closeModal(); });

export let toastTimer;
export function toast(msg) {
  let t = $('.toast');
  if (!t) { t = document.createElement('div'); t.className = 'toast'; document.body.appendChild(t); }
  t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 3200);
}
export const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
