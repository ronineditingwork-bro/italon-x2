// Новогоднее настроение: снег и два снеговика, которые бегают по низу экрана и кидаются снежками.
// Холст поверх страницы не ловит клики. Кнопка-снежинка выключает анимацию (запоминается в localStorage).
// Сезон — с 15 декабря по 14 января (каждый год сам). Без анимации: reduced-motion, Lab, конфигураторы и игра.
const KEY = 'italon-winter-off';
const G = 900;                 // «гравитация» снежка, px/с²

export function inSeason(d = new Date()) {
  return (d.getMonth() === 11 && d.getDate() >= 15) || (d.getMonth() === 0 && d.getDate() <= 14);
}

export function init() {
  let off = false; try { off = localStorage.getItem(KEY) === '1'; } catch { /* приватный режим — снег включён */ }
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'winter-toggle';
  button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M9 4l3 2 3-2M9 20l3-2 3 2"/></svg>';
  document.body.append(button);
  let stop = null;
  const render = () => {
    button.setAttribute('aria-pressed', String(!off));
    button.setAttribute('aria-label', off ? 'Включить новогоднюю анимацию' : 'Выключить новогоднюю анимацию');
    button.title = button.getAttribute('aria-label');
    if (off && stop) { stop(); stop = null; } else if (!off && !stop) stop = start();
  };
  button.addEventListener('click', () => { off = !off; try { localStorage.setItem(KEY, off ? '1' : '0'); } catch { /* не запомнили */ } render(); });
  render();
}

function start() {
  const canvas = document.createElement('canvas');
  canvas.className = 'winter-layer'; canvas.setAttribute('aria-hidden', 'true');
  document.body.append(canvas);
  const ctx = canvas.getContext('2d');
  let W = 0, H = 0, raf = 0, last = performance.now();
  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight;
    canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize(); addEventListener('resize', resize);

  const small = W < 700;
  const size = small ? 44 : 64;          // высота снеговика
  const flakes = Array.from({ length: small ? 35 : 70 }, () => ({ x: Math.random() * W, y: Math.random() * H, r: 1 + Math.random() * 2.2, v: 18 + Math.random() * 30, p: Math.random() * 6 }));
  const men = [0.2, 0.75].map((f, i) => ({ x: W * f, dir: i ? -1 : 1, speed: (small ? 45 : 70) + i * 12, t: Math.random() * 6, cool: 1.5 + i * 1.7, wind: 0, wobble: 0, scarf: i ? '#2f6f9f' : '#b3261e' }));
  const balls = [], puffs = [];
  let lift = 0;                          // липкая панель с ценой на телефоне: снеговики бегают над ней
  const ground = () => H - 6 - lift;

  const throwAt = (a, b) => {
    const T = Math.min(1.4, Math.max(0.6, Math.abs(b.x - a.x) / 320));
    const tx = b.x + b.dir * b.speed * T + (Math.random() - 0.5) * size * 1.6;   // упреждение и промахи
    const x0 = a.x + a.dir * size * 0.35, y0 = ground() - size * 0.7, ty = ground() - size * 0.55;
    balls.push({ x: x0, y: y0, vx: (tx - x0) / T, vy: (ty - y0 - 0.5 * G * T * T) / T, target: b });
  };
  const puff = (x, y, n) => { for (let i = 0; i < n; i++) puffs.push({ x, y, vx: (Math.random() - 0.5) * 160, vy: -Math.random() * 140, life: 0.6 }); };

  const step = dt => {
    lift = document.querySelector('.pdp-bar.is-shown')?.offsetHeight || 0;
    for (const f of flakes) {
      f.y += f.v * dt; f.p += dt; f.x += Math.sin(f.p) * 10 * dt;
      if (f.y > H) { f.y = -4; f.x = Math.random() * W; }
    }
    men.forEach((m, i) => {
      const other = men[1 - i];
      m.t += dt; m.cool -= dt; m.wobble = Math.max(0, m.wobble - dt * 2);
      if (m.wind > 0) {                       // замах: стоит лицом к сопернику
        m.wind -= dt; m.dir = Math.sign(other.x - m.x) || 1;
        if (m.wind <= 0) { throwAt(m, other); m.cool = 2 + Math.random() * 3; }
        return;
      }
      m.x += m.dir * m.speed * dt;
      if (m.x < size) m.dir = 1; else if (m.x > W - size) m.dir = -1;
      else if (Math.random() < dt * 0.25) m.dir *= -1;
      if (m.cool <= 0 && Math.abs(other.x - m.x) > size * 2.5) m.wind = 0.45;
    });
    for (let i = balls.length - 1; i >= 0; i--) {
      const b = balls[i]; b.vy += G * dt; b.x += b.vx * dt; b.y += b.vy * dt;
      const t = b.target, hit = Math.hypot(b.x - t.x, b.y - (ground() - size * 0.5)) < size * 0.4;
      if (hit) { t.wobble = 1; puff(b.x, b.y, 12); balls.splice(i, 1); }
      else if (b.y > ground()) { puff(b.x, ground(), 6); balls.splice(i, 1); }
    }
    for (let i = puffs.length - 1; i >= 0; i--) {
      const p = puffs[i]; p.life -= dt; p.vy += G * 0.5 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.life <= 0) puffs.splice(i, 1);
    }
  };

  const snowman = m => {
    const run = m.wind > 0 ? 0 : Math.sin(m.t * 14);
    const bob = Math.abs(run) * size * 0.06, s = size;
    ctx.save();
    ctx.translate(m.x, ground() - bob);
    ctx.rotate(m.dir * (m.wind > 0 ? -0.12 : 0.08) + Math.sin(m.t * 30) * 0.15 * m.wobble);
    ctx.fillStyle = 'rgba(0,0,0,.08)'; ctx.beginPath(); ctx.ellipse(0, bob, s * 0.32, s * 0.05, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#f6fafd'; ctx.strokeStyle = '#a9b8c6'; ctx.lineWidth = 1.2;
    for (const [y, r] of [[-s * 0.2, s * 0.22], [-s * 0.55, s * 0.17], [-s * 0.84, s * 0.13]]) { ctx.beginPath(); ctx.arc(0, y, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    ctx.strokeStyle = '#6b4a2b'; ctx.lineWidth = 1.6; ctx.lineCap = 'round';   // руки-веточки
    const armBack = m.wind > 0 ? -1.2 : run * 0.6;
    ctx.beginPath(); ctx.moveTo(-m.dir * s * 0.14, -s * 0.58); ctx.lineTo(-m.dir * s * 0.36, -s * 0.66 + armBack * s * 0.1);
    ctx.moveTo(m.dir * s * 0.14, -s * 0.58); ctx.lineTo(m.dir * s * (m.wind > 0 ? 0.12 : 0.36), -s * (m.wind > 0 ? 0.92 : 0.62) - run * s * 0.06); ctx.stroke();
    ctx.fillStyle = m.scarf; ctx.fillRect(-s * 0.15, -s * 0.73, s * 0.3, s * 0.06);   // шарф
    ctx.fillRect(-m.dir * s * 0.1, -s * 0.73, s * 0.05 * -m.dir, s * 0.16);
    ctx.fillStyle = '#151515';
    ctx.beginPath(); ctx.arc(m.dir * s * 0.03, -s * 0.88, s * 0.018, 0, Math.PI * 2); ctx.arc(m.dir * s * 0.08, -s * 0.88, s * 0.018, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#e8731f'; ctx.beginPath(); ctx.moveTo(m.dir * s * 0.08, -s * 0.84); ctx.lineTo(m.dir * s * 0.22, -s * 0.82); ctx.lineTo(m.dir * s * 0.08, -s * 0.8); ctx.fill();   // морковка
    ctx.fillStyle = '#151515'; ctx.fillRect(-s * 0.1, -s * 1.0, s * 0.2, s * 0.04); ctx.fillRect(-s * 0.07, -s * 1.13, s * 0.14, s * 0.13);   // шляпа
    ctx.restore();
  };

  const draw = () => {
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#d3e0ec';               // голубоватый — снег виден и на белом фоне, и на фото
    for (const f of flakes) { ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill(); }
    men.forEach(snowman);
    ctx.fillStyle = '#e6eff7'; ctx.strokeStyle = '#a9b8c6'; ctx.lineWidth = 1;
    for (const b of balls) { ctx.beginPath(); ctx.arc(b.x, b.y, size * 0.07, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    for (const p of puffs) { ctx.globalAlpha = Math.max(0, p.life / 0.6); ctx.beginPath(); ctx.arc(p.x, p.y, 2, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    ctx.globalAlpha = 1;
  };

  const frame = now => {
    step(Math.min(0.05, (now - last) / 1000)); last = now;   // после паузы вкладки — без скачка
    draw(); raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  return () => { cancelAnimationFrame(raf); removeEventListener('resize', resize); canvas.remove(); };
}
