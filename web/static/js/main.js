/* จุดเริ่มต้น: โหลดรายการคำ แล้วเลือกหน้าตาม URL (#/learn, #/quiz/...) */
import { getWords } from './api.js';
import { DATA, store, progress, markLearned, catById, setData } from './state.js';
import { view, closeModal, toast } from './ui.js';
import { Camera } from './camera.js';
import { renderHome } from './pages/home.js';
import { renderLearnList, renderQuizList } from './pages/lists.js';
import { renderLearn } from './pages/learn.js';
import { renderQuiz } from './pages/quiz.js';

/* ================= เส้นทาง ================= */
function route() {
  if (!DATA) return;
  closeModal();
  const [page, a, b] = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  if ((page === 'learn' || page === 'quiz') && catById(a)) Camera.detach();
  else Camera.stop();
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

getWords().then((d) => { setData(d); route(); }).catch(() => {
  view.innerHTML = `<section class="list wrap"><div class="list-head"><h1>ยังต่อเซิร์ฟเวอร์ไม่ได้</h1></div>
    <p class="muted">เปิด backend แล้วเข้า http://127.0.0.1:8000 (ดูวิธีใน web/README.md)</p></section>`;
});

// ให้โหมดทดสอบ (mock.js) เรียกใช้ได้ เพราะไฟล์นี้เป็น module ตัวแปรจึงไม่เป็น global
window.TSL = { route, progress, store, toast, Camera, catById, markLearned, get DATA() { return DATA; } };
