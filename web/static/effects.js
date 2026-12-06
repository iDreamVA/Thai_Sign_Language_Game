/* เอฟเฟกต์เคลื่อนไหว ดัดแปลงแนวคิดจาก Magic UI (MIT, magicui.design) ให้ใช้กับ JavaScript ธรรมดา
   - Fx.fireworks()  พลุเต็มจอแบบช้า ๆ (แบบตัวอย่าง Confetti "Fireworks" ของ Magic UI ซึ่งใช้ canvas-confetti)
   - Fx.cannons()    พลุสั้น ๆ ยิงจากสองข้างจอ (แบบ "Side Cannons")
   - Fx.number()     ตัวเลขค่อย ๆ วิ่งไปค่าใหม่ (แบบ Number Ticker)
   - Fx.reveal()     ค่อย ๆ ปรากฏพร้อมหายเบลอ ทีละชิ้น (แบบ Blur Fade) */
const Fx = (() => {
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const COLORS = ['#F2B84B', '#F7D58C', '#E8875B', '#ECEBE6', '#FFFFFF', '#F5A623'];
  const rand = (a, b) => a + Math.random() * (b - a);

  let canvas, ctx, parts = [], raf = 0, dpr = 1;
  function ensureCanvas() {
    if (canvas) return;
    canvas = document.createElement('canvas');
    canvas.className = 'fx-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.appendChild(canvas);
    ctx = canvas.getContext('2d');
    const size = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr;
    };
    size(); addEventListener('resize', size);
  }

  // ยิงพลุหนึ่งลูก ณ ตำแหน่ง (x, y) เป็นสัดส่วนของจอ 0..1
  function burst({ x, y, count = 50, spread = 360, angle = 90, velocity = 30, ticks = 60, scalar = 1, slow = 1 }) {
    ensureCanvas();
    const ox = x * innerWidth, oy = y * innerHeight;
    for (let i = 0; i < count; i++) {
      const dir = (-angle + rand(-spread / 2, spread / 2)) * Math.PI / 180;
      parts.push({
        x: ox, y: oy, a: dir,
        v: velocity * rand(0.5, 1) * 0.5 + velocity * 0.25,
        wobble: rand(0, 10), ws: rand(0.05, 0.11), tilt: rand(0, Math.PI), tiltS: rand(-0.2, 0.2),
        color: COLORS[(Math.random() * COLORS.length) | 0], round: Math.random() < 0.35,
        life: 0, ticks: ticks * rand(1.6, 2.4), size: rand(5, 9) * scalar, slow,
      });
    }
    if (!raf) raf = requestAnimationFrame(frame);
  }

  let last = 0;
  function frame(now) {
    // คิดตามเวลาจริง จอ 60Hz หรือ 144Hz จะได้ความยาวเท่ากัน
    const dt = last ? Math.min(3, (now - last) / (1000 / 60)) : 1;
    last = now;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    parts = parts.filter((p) => p.life < p.ticks && p.y < innerHeight + 40);
    for (const p of parts) {
      p.life += dt;
      const k = p.slow * dt;                   // slow < 1 = เคลื่อนช้าลง (สโลว์โมชัน)
      p.x += Math.cos(p.a) * p.v * k;
      p.y += (Math.sin(p.a) * p.v + 2.2) * k;  // แรงโน้มถ่วง
      p.v *= 1 - 0.08 * k;                     // ความเร็วลดลง
      p.wobble += p.ws * k; p.tilt += p.tiltS * k;
      const fade = 1 - p.life / p.ticks;
      ctx.globalAlpha = Math.max(0, Math.min(1, fade * 1.4));
      ctx.fillStyle = p.color;
      const wx = p.x + 6 * Math.cos(p.wobble), s = p.size;
      ctx.beginPath();
      if (p.round) ctx.ellipse(wx, p.y, s * 0.45, s * 0.45 * Math.abs(Math.cos(p.tilt)) + 1, 0, 0, Math.PI * 2);
      else { ctx.save(); ctx.translate(wx, p.y); ctx.rotate(p.tilt); ctx.rect(-s / 2, -s / 4, s, s / 2 * Math.abs(Math.cos(p.wobble)) + 1); ctx.restore(); }
      ctx.fill();
    }
    ctx.globalAlpha = 1;
    raf = parts.length ? requestAnimationFrame(frame) : 0;
    if (!raf) last = 0;
    if (!raf) ctx.clearRect(0, 0, innerWidth, innerHeight);
  }

  let fwTimer = 0;
  // พลุเต็มจอแบบช้า ๆ ราว 1 วินาที ยิงทุก 250ms จากซ้ายและขวา ลูกเล็กลงเรื่อย ๆ
  function fireworks(duration = 500) {
    if (reduced()) return burst({ x: 0.5, y: 0.35, count: 60, velocity: 22 });
    clearInterval(fwTimer);
    const end = Date.now() + duration;
    const shoot = () => {
      const left = end - Date.now();
      if (left <= 0) return clearInterval(fwTimer);
      const count = Math.max(40, Math.round(70 * (left / duration)));
      burst({ x: rand(0.1, 0.3), y: rand(0.1, 0.5), count, slow: 0.45, ticks: 28 });
      burst({ x: rand(0.7, 0.9), y: rand(0.1, 0.5), count, slow: 0.45, ticks: 28 });
    };
    shoot(); fwTimer = setInterval(shoot, 250);
  }

  // พลุสั้น ๆ จากขอบซ้ายและขวา
  function cannons(duration = 900) {
    if (reduced()) return;
    const end = Date.now() + duration;
    (function go() {
      burst({ x: 0, y: 0.6, count: 4, angle: 60, spread: 55, velocity: 60, ticks: 50 });
      burst({ x: 1, y: 0.6, count: 4, angle: 120, spread: 55, velocity: 60, ticks: 50 });
      if (Date.now() < end) requestAnimationFrame(go);
    })();
  }

  // ตัวเลขวิ่งไปหาค่าใหม่แบบนุ่ม ๆ (ใช้ซ้ำได้ระหว่างที่ค่ายังเปลี่ยน)
  function number(el, to, { suffix = '<small>%</small>', ms = 450 } = {}) {
    if (!el) return;
    to = Math.round(to);
    if (el._fxTo === to && ms > 0) return;
    const from = el._fxVal ?? (parseInt(el.textContent, 10) || 0);
    el._fxTo = to;
    cancelAnimationFrame(el._fxRaf);
    if (reduced() || from === to || ms <= 0) { el._fxVal = to; el.innerHTML = to + suffix; return; }
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - k, 3);
      el._fxVal = Math.round(from + (to - from) * e);
      el.innerHTML = el._fxVal + suffix;
      if (k < 1) el._fxRaf = requestAnimationFrame(step);
    };
    el._fxRaf = requestAnimationFrame(step);
  }

  // ให้ชิ้นส่วนค่อย ๆ ปรากฏทีละชิ้น
  function reveal(root, selector) {
    if (reduced() || !root) return;
    root.querySelectorAll(selector).forEach((el, i) => {
      el.style.setProperty('--fx-d', `${Math.min(i, 10) * 50}ms`);
      el.classList.add('fx-in');
      el.addEventListener('animationend', () => el.classList.remove('fx-in'), { once: true });
    });
  }

  return { fireworks, cannons, burst, number, reveal };
})();
