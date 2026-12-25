// Новогоднее настроение: снег и два 3D-снеговика, Пухлик и Длинный: бегают, прыгают, танцуют и кидаются снежками.
// Кадры — листы 8×6 в /media/winter, рендер из модели Blender: scripts/winter.
// Холст поверх страницы не ловит клики. Кнопка-снежинка выключает анимацию (запоминается в localStorage).
// Сезон — с 15 декабря по 14 января (каждый год сам). При reduced-motion остаётся только полоса с отсчётом, во время самой игры X2 слой прячется.
const KEY = 'italon-winter-off';
const G = 900;                 // «гравитация» снежка и прыжка, px/с²
// [первый кадр, число кадров, кадров в секунду] — порядок задан в scripts/winter/render.py
const ANIM = { run: [0, 10, 15], throw: [10, 8, 13], hit: [18, 8, 7], jump: [26, 4, 0], laugh: [30, 8, 11], dance: [38, 10, 11] };
const RELEASE = 5;              // кадр броска, с которого снежок уже летит
const GROUND = 0.42 / 4.9;      // высота земли над низом кадра

export function inSeason(d = new Date()) {
  return (d.getMonth() === 11 && d.getDate() >= 15) || (d.getMonth() === 0 && d.getDate() <= 14);
}

/** Сколько осталось до ближайшего Нового года по часам посетителя; с 1 по 14 января — сам наступивший год (done). */
export function countdown(now = new Date()) {
  if (now.getMonth() === 0 && now.getDate() <= 14) return { year: now.getFullYear(), done: true };
  const year = now.getFullYear() + 1, s = Math.max(0, Math.ceil((new Date(year, 0, 1) - now) / 1000));
  return { year, done: false, parts: [Math.floor(s / 86400), Math.floor(s / 3600) % 24, Math.floor(s / 60) % 60, s % 60] };
}

const plural = (n, one, few, many) => (n % 10 === 1 && n % 100 !== 11 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many);
const UNITS = [['день', 'дня', 'дней'], ['час', 'часа', 'часов'], ['минута', 'минуты', 'минут'], ['секунда', 'секунды', 'секунд']];

/** Полоса над шапкой: год и обратный отсчёт. В MATERIAL LAB (во весь экран) обычной шапки нет — нет и полосы. */
function yearBar() {
  const header = document.querySelector('body:not(.lab-body) .site-header'); if (!header) return;
  const bar = document.createElement('div'); bar.className = 'year-bar'; header.before(bar);
  let shown = '', timer = 0;
  const tick = () => {
    const c = countdown(), mode = c.year + String(c.done);
    if (mode !== shown) {                // первый показ и сама полночь
      shown = mode;
      const img = `<img src="${document.documentElement.dataset.root || './'}media/winter/${c.year}.webp" width="519" height="206" alt="${c.year}">`;
      bar.innerHTML = c.done ? `<span>С Новым</span>${img}<span>годом!</span>`
        : `<span>До Нового года</span>${img}<span class="year-bar__time" role="timer">${UNITS.map(() => '<span><b></b> <i></i></span>').join('')}</span>`;
    }
    if (c.done) return clearInterval(timer);
    bar.querySelectorAll('.year-bar__time > span').forEach((el, i) => { el.firstChild.textContent = i ? String(c.parts[i]).padStart(2, '0') : c.parts[i]; el.lastChild.textContent = plural(c.parts[i], ...UNITS[i]); });
  };
  timer = setInterval(tick, 1000); tick();
}

export function init({ animate = true } = {}) {
  yearBar();
  if (!animate) return;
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
  const heavy = ['lab', 'outdoor', 'pool'].includes(document.documentElement.dataset.page);   // там своя тяжёлая графика: слой легче и реже
  let W = 0, H = 0, raf = 0, last = performance.now();
  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, heavy ? 1.5 : 2);
    W = innerWidth; H = innerHeight;
    canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize(); addEventListener('resize', resize);

  const small = Math.min(W, H) < 700;
  const cell = small ? 116 : 180;        // сторона кадра на экране; сам снеговик — около 2/3
  const sheets = ['a', 'b'].map(n => { const img = new Image(); img.src = `${document.documentElement.dataset.root || './'}media/winter/${n}${small ? '-s' : ''}.webp`; return img; });
  const rnd = (a, b) => a + Math.random() * (b - a);
  const flakes = Array.from({ length: small ? 35 : 70 }, () => ({ x: Math.random() * W, y: Math.random() * H, r: rnd(1, 3.2), v: rnd(18, 48), p: rnd(0, 6) }));
  // выбегают из-за краёв экрана навстречу друг другу
  const men = [0, 1].map(i => ({ x: i ? W + cell / 2 : -cell / 2, y: 0, vy: 0, dir: i ? -1 : 1, speed: (small ? 85 : 150) * (i ? 1.12 : 1), act: 'run', t: i * 0.3, left: rnd(1.5, 2.5), thrown: false }));
  const balls = [], puffs = [];
  let lift = 0;                          // панели внизу (цена и меню Lab на телефоне, cookie): снеговики бегают над ними
  const ground = () => H - 4 - lift;
  const set = (m, act, left) => { m.act = act; m.t = 0; m.left = left; m.thrown = false; };
  const face = (m, o) => { m.dir = Math.sign(o.x - m.x) || 1; };

  const throwAt = (a, b) => {
    const T = Math.min(1.3, Math.max(0.55, Math.abs(b.x - a.x) / 480));
    const tx = b.x + (b.act === 'run' ? b.dir * b.speed * T : 0) + rnd(-0.4, 0.4) * cell;   // упреждение и промахи
    const x0 = a.x + a.dir * cell * 0.2, y0 = ground() - a.y - cell * 0.45, ty = ground() - cell * 0.35;
    balls.push({ x: x0, y: y0, vx: (tx - x0) / T, vy: (ty - y0 - 0.5 * G * T * T) / T, from: a, target: b });
  };
  const puff = (x, y, n) => { for (let i = 0; i < n; i++) puffs.push({ x, y, r: rnd(1.5, small ? 3 : 5), vx: rnd(-130, 130), vy: rnd(-190, 20), life: 0.7 }); };

  const next = (m, o) => {               // что вытворить дальше
    const far = Math.abs(o.x - m.x) > cell * 1.3, dice = Math.random();
    if (m.act !== 'run') { if (Math.random() < 0.5) m.dir *= -1; set(m, 'run', rnd(0.7, 2.2)); }
    else if (far && dice < 0.5) { face(m, o); set(m, 'throw', 8 / 13); }
    else if (dice < 0.75) { set(m, 'jump', 9); m.vy = rnd(380, small ? 480 : 640); }
    else if (dice < 0.87) { set(m, 'dance', rnd(1.8, 2.8)); if (o.act === 'run') set(o, 'dance', m.left); }
    else { m.dir *= -1; set(m, 'run', rnd(0.8, 2)); }
  };

  const step = dt => {
    lift = Math.max(0, ...[...document.querySelectorAll('.pdp-bar.is-shown, .cookie-note:not([hidden])' + (W <= 760 ? ', .lab__panel' : ''))].map(el => H - el.getBoundingClientRect().top));
    for (const f of flakes) {
      f.y += f.v * dt; f.p += dt; f.x += Math.sin(f.p) * 10 * dt;
      if (f.y > H) { f.y = -4; f.x = Math.random() * W; }
    }
    men.forEach((m, i) => {
      const o = men[1 - i];
      m.t += dt; m.left -= dt;
      if (m.act === 'run' || m.act === 'jump') m.x += m.dir * m.speed * dt;
      if (m.x < cell * 0.4) m.dir = 1; else if (m.x > W - cell * 0.4) m.dir = -1;
      if (m.act === 'jump') {
        if (m.t > 0.12 && m.left > 1) {   // после приседа — полёт
          m.y += m.vy * dt; m.vy -= G * dt;
          if (m.y <= 0 && m.vy < 0) { m.y = 0; m.left = 0.16; puff(m.x, ground(), 8); }
        }
      }
      if (m.act === 'throw' && !m.thrown && m.t * ANIM.throw[2] >= RELEASE) { m.thrown = true; throwAt(m, o); }
      if (m.left <= 0) next(m, o);
    });
    for (let i = balls.length - 1; i >= 0; i--) {
      const b = balls[i], m = b.target; b.vy += G * dt; b.x += b.vx * dt; b.y += b.vy * dt;
      if (Math.hypot(b.x - m.x, (b.y - (ground() - m.y - cell * 0.35)) * 0.7) < cell * 0.2) {
        puff(b.x, b.y, 18); balls.splice(i, 1); m.y = 0; m.dir = -Math.sign(b.vx) || 1; set(m, 'hit', 8 / 7);
        if (b.from.act !== 'jump' && b.from.act !== 'hit') set(b.from, 'laugh', 1.6);
      } else if (b.y > ground()) { puff(b.x, ground(), 8); balls.splice(i, 1); }
    }
    for (let i = puffs.length - 1; i >= 0; i--) {
      const p = puffs[i]; p.life -= dt; p.vy += G * 0.5 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.life <= 0) puffs.splice(i, 1);
    }
  };

  const snowman = (m, i) => {
    const img = sheets[i]; if (!img.complete || !img.naturalWidth) return;   // листы ещё едут — пока только снег
    const [first, count, fps] = ANIM[m.act], s = img.naturalWidth / 8;
    const f = first + (m.act === 'jump' ? (m.left < 1 ? 3 : m.t <= 0.12 ? 0 : m.vy > 0 ? 1 : 2) : m.act === 'throw' || m.act === 'hit' ? Math.min(count - 1, Math.floor(m.t * fps)) : Math.floor(m.t * fps) % count);
    const near = Math.max(0.35, 1 - m.y / (cell * 1.5));                      // тень тает в прыжке
    ctx.fillStyle = `rgba(40,60,85,${0.16 * near})`; ctx.beginPath(); ctx.ellipse(m.x, ground() - 2, cell * 0.2 * near, cell * 0.03 * near, 0, 0, Math.PI * 2); ctx.fill();
    ctx.save(); ctx.translate(m.x, ground() - m.y + cell * GROUND); ctx.scale(m.dir, 1);   // в кадрах снеговики смотрят вправо
    ctx.drawImage(img, f % 8 * s, Math.floor(f / 8) * s, s, s, -cell / 2, -cell, cell, cell);
    ctx.restore();
  };

  const draw = () => {
    ctx.clearRect(0, 0, W, H);
    if (document.querySelector('.x2-game__stage.is-live')) return;             // идёт игра — не мешаем
    ctx.fillStyle = '#d3e0ec';               // голубоватый — снег виден и на белом фоне, и на фото
    for (const f of flakes) { ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill(); }
    men.forEach(snowman);
    ctx.fillStyle = '#eef4fa'; ctx.strokeStyle = '#a9bccd'; ctx.lineWidth = 1;
    for (const b of balls) { ctx.beginPath(); ctx.arc(b.x, b.y, cell * 0.045, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    for (const p of puffs) { ctx.globalAlpha = Math.max(0, p.life / 0.7); ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); }
    ctx.globalAlpha = 1;
  };

  const frame = now => {
    if (heavy && now - last < 30) { raf = requestAnimationFrame(frame); return; }
    step(Math.min(0.05, (now - last) / 1000)); last = now;   // после паузы вкладки — без скачка
    draw(); raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  return () => { cancelAnimationFrame(raf); removeEventListener('resize', resize); canvas.remove(); };
}
