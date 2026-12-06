import { view, $, I } from '../ui.js';
import { Camera } from '../camera.js';

/* ================= หน้าแรก ================= */
export const DEMO_CLIP = 'clips/demo.mp4'; // คลิปสอนใช้เว็บในหน้าแรก
export function renderHome() {
  Camera.stop();
  view.innerHTML = `
  <section class="home wrap">
    <div class="hero">
      <div class="hero-text">
        <h1><span>ฝึกภาษามือ</span><span class="ac">คือง่ายอะ</span></h1>
        <div class="cta">
          <a class="btn p" href="#/learn">เริ่มเรียน ${I.arrow}</a>
          <p>ดูคลิป ทำท่าตามหน้ากล้อง แล้วดูว่าทำได้ตรงกี่&nbsp;%</p>
        </div>
      </div>
      <div class="media" id="demo">
        <video src="${DEMO_CLIP}" playsinline preload="metadata"></video>
        <button class="play" id="demo-play" aria-label="เล่นคลิปสอนใช้งาน">${I.play}</button>
      </div>
    </div>
  </section>`;
  // คลิปสอนใช้เว็บ: เล่นในกล่องนี้อย่างเดียว ไม่พาไปหน้าอื่น
  const box = $('#demo'), vid = $('#demo video'), play = $('#demo-play');
  const missing = () => {
    vid.remove(); play.remove();
    box.insertAdjacentHTML('beforeend', `<div class="media-msg"><div><b>ยังไม่มีคลิปสอนใช้งาน</b><span class="msg-t">วางไฟล์ไว้ที่ web/static/${DEMO_CLIP}</span></div></div>`);
  };
  vid.onerror = missing;
  play.onclick = () => { vid.play().catch(() => {}); };
  vid.onplay = () => { play.hidden = true; };
  vid.onpause = vid.onended = () => { play.hidden = false; };
  vid.onclick = () => (vid.paused ? vid.play() : vid.pause());
}
