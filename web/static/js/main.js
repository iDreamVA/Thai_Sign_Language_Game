/* จุดเริ่มต้น: โหลดรายการคำและความคืบหน้าจาก OOP Backend แล้วเลือกหน้าตาม URL */
import { getCategoriesData } from './api.js';
import { vocabulary, progress } from './state.js';
import { view, closeModal, toast } from './ui.js';
import { Camera } from './camera.js';
import { renderHome } from './pages/home.js';
import { renderLearnList, renderQuizList } from './pages/lists.js';
import { renderLearn } from './pages/learn.js';
import { renderQuiz } from './pages/quiz.js';

function route() {
  if (!vocabulary.ready) return;
  closeModal();
  const [page, a, b] = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  if ((page === 'learn' || page === 'quiz') && vocabulary.find(a)) Camera.detach();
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

getCategoriesData().then((data) => {
  vocabulary.load(data);
  progress.syncFromBackend(data.categories);
  route();
}).catch(() => {
  view.innerHTML = `<section class="list wrap"><div class="list-head"><h1>ยังต่อเซิร์ฟเวอร์ไม่ได้</h1></div>
    <p class="muted">เปิด backend แล้วเข้า http://127.0.0.1:8000 (ดูวิธีใน web/README.md)</p></section>`;
});

window.TSL = { route, progress, vocabulary, toast, Camera };
