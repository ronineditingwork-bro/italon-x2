// Рендер снеговиков новогоднего слоя в листы кадров: node scripts/winter/render.cjs [--test] → <out>/a.png, b.png (сборка в WebP — scripts/winter/pack.py).
// Нужен Playwright с Chromium. Порядок и число кадров в ANIM обязаны совпадать с FRAMES в site/js/winter.mjs.
const { readFileSync, writeFileSync, mkdirSync } = require('node:fs');
const { join } = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const out = process.env.OUT || '/tmp/winter'; mkdirSync(out, { recursive: true });
const test = process.argv.includes('--test');
const W = 320, H = 320, AA = test ? 1.5 : 3;

const S = Math.sin, C = Math.cos, TAU = Math.PI * 2, lerp = (a, b, t) => a + (b - a) * t;
const base = who => ({ who, lean: 0, sy: 1, lift: 0, yaw: .55, headTilt: 0, nod: 0, turn: 0, elbow: .1, ball: 0, lidL: .75, lidR: .75, lidTilt: 0, pupil: .3, open: .12, smile: 1, wide: 1, flop: 0, T: 0, dizzy: 0,
  headO: [0, 0, 0], footL: [0, 0, 0], footR: [0, 0, 0], look: [.12, .02], ...(who ? { handL: [-.72, 1.1, .2], handR: [.72, 1.1, .2] } : { handL: [-1, .95, .25], handR: [1, .95, .25] }) });
// поза = t (0…1) → изменения к базовой; hy — высота рук конкретного героя
const ANIM = {
  run: [10, (t, w) => { const a = t * TAU, hy = w ? 1.2 : 1.05, hx = w ? .6 : .86; return { lean: -.16, sy: 1 + .07 * C(a * 2), lift: .13 * Math.abs(S(a)), yaw: .85, headTilt: .05 * S(a), nod: .1 + .05 * C(a * 2), footL: [.42 * S(a), .26 * Math.max(0, C(a)), .7 * Math.min(0, S(a)) * -1], footR: [-.42 * S(a), .26 * Math.max(0, -C(a)), .7 * Math.max(0, S(a))],
    handL: [-hx, hy + .22 * S(a), .1 - .5 * S(a)], handR: [hx, hy - .22 * S(a), .1 + .5 * S(a)], elbow: .16, open: .2, smile: 1.3, lidL: .95, lidR: .95, flop: .28 * S(a * 2), T: a }; }],
  throw: [8, (t, w) => { const hy = w ? 1.5 : 1.2, k = t < .5 ? t / .5 : 1, r = t < .5 ? 0 : (t - .5) / .5, e = r * r * (3 - 2 * r); return { yaw: lerp(.9, .6, e), lean: lerp(.05 + .22 * k, -.34, e), sy: lerp(1 - .06 * k, 1.05, e), headTilt: lerp(.12, -.05, e), ball: t < .7 ? 1 : 0, handR: [lerp(w ? .62 : .9, w ? .5 : .75, e), lerp(hy + .75 * k, hy + (e < .6 ? .75 : .1), e), lerp(-.55 * k, .95, e)], handL: [w ? -.6 : -.9, lerp(hy + .15, hy - .3, e), lerp(.6, -.3, e)], footL: [lerp(.3, .32, e), lerp(.22 * k, 0, e), 0], footR: [lerp(-.2, -.34, e), 0, lerp(0, .5, e)],
    elbow: -.05, lidL: lerp(.3, 1, e), lidR: lerp(.3, 1, e), lidTilt: lerp(-.42, -.2, e), open: lerp(.05, .24, e), smile: 1.25, look: [.2, 0], flop: lerp(.1, -.4, e), T: 1 + t * 3 }; }],
  hit: [8, (t, w) => { const k = Math.exp(-3 * t), o = S(t * TAU * 1.5), hy = w ? 1.45 : 1.15; return { lean: .3 * k + .06 * o, sy: 1 - .24 * k * C(t * 11), yaw: .4, headTilt: .24 * k + .22 * o * (1 - k), nod: .2 * k, headO: [0, .16 * k * Math.abs(S(t * 9)), -.05], handL: [w ? -.85 : -1.1, hy + .35 * k + .1 * o, .3], handR: [w ? .85 : 1.1, hy + .4 * k - .1 * o, .3], footL: [.15, .2 * k, 0], footR: [.05, 0, 0],
    dizzy: 1, lidL: 1.2, lidR: 1.2, lidTilt: .3, open: .2, smile: -.5, wide: .55, flop: .4 * o, T: t * TAU }; }],
  jump: [4, (t, w) => { const i = Math.round(t * 4), up = w ? 2.15 : 1.75; const q = [{ sy: .72, lift: 0, lean: -.1, handL: [-.7, .8, -.45], handR: [.7, .8, -.45], lidL: .4, lidR: .4, open: .04 },
      { sy: 1.14, lift: .1, lean: -.14, handL: [w ? -.55 : -.85, up, .2], handR: [w ? .55 : .85, up, .2], footL: [-.25, .0, .7], footR: [.1, .12, .4], open: .27, flop: -.5 },
      { sy: 1.06, lift: .1, lean: .05, handL: [w ? -.95 : -1.2, w ? 1.75 : 1.4, .1], handR: [w ? .95 : 1.2, w ? 1.75 : 1.4, .1], footL: [.25, .1, -.3], footR: [-.12, .05, -.2], open: .27, flop: .7, look: [.1, -.2] },
      { sy: .70, lift: 0, handL: [w ? -.85 : -1.15, .9, .2], handR: [w ? .85 : 1.15, .9, .2], lidL: .1, lidR: .1, open: .08, flop: -.3 }][i]; return { smile: 1.3, lidL: 1.2, lidR: 1.2, yaw: .7, ...q }; }],
  laugh: [8, (t, w) => { const a = t * TAU, hy = w ? 1.15 : .95; return { yaw: .5, lean: .13 + .05 * S(a * 2), sy: 1 + .06 * S(a * 2), nod: .16 + .08 * S(a * 2), headTilt: .08 * S(a), handL: [w ? -.3 : -.42, hy, w ? .62 : .84], handR: [w ? .75 : 1.0, w ? 1.55 : 1.3, .75], elbow: .06, lidL: -.55, lidR: -.55, lidTilt: .25, open: .26, smile: 1.45, wide: 1.12, footL: [0, .12 * Math.max(0, S(a)), 0], footR: [0, .12 * Math.max(0, -S(a)), 0], flop: .2 * S(a * 2), T: a }; }],
  dance: [10, (t, w) => { const a = t * TAU, hy = w ? 1.9 : 1.6; return { yaw: .45 * S(a), lean: .17 * S(a), sy: 1 + .07 * C(a * 2), lift: .1 * Math.abs(S(a)), headTilt: -.2 * S(a), handL: [w ? -.7 : -1, hy + .3 * S(a), .2], handR: [w ? .7 : 1, hy - .3 * S(a), .2], footL: [.1, .22 * Math.max(0, S(a)), 0], footR: [.1, .22 * Math.max(0, -S(a)), 0], lidL: S(a) > .5 ? -.8 : 1, lidR: 1, open: .22, smile: 1.4, look: [-.2 * S(a), .05], flop: .35 * S(a), T: a }; }],
};
module.exports = { ANIM, W, H };

if (require.main === module) (async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const frag = readFileSync(join(__dirname, 'snowman.glsl'), 'utf8');
  const jobs = [0, 1].map(who => ({ who, frames: Object.values(ANIM).flatMap(([n, f]) => Array.from({ length: n }, (_, i) => ({ ...base(who), ...f(i / n, who) }))) }));
  if (test) for (const j of jobs) { const pick = (process.env.PICK || '0,2,7,11,15,18,23,27,28,31,38,40').split(',').map(Number); j.frames = pick.map(i => j.frames[i]); }
  const started = Date.now();
  await Promise.all(jobs.map(async j => {
    const page = await browser.newPage(); page.on('console', m => console.log(m.text())); await page.setContent('<canvas></canvas>');
    await page.evaluate(([frag, w, h]) => {
      const c = document.querySelector('canvas'); c.width = w; c.height = h; const g = window.g = c.getContext('webgl2', { preserveDrawingBuffer: true, premultipliedAlpha: false, antialias: false }); const pr = window.pr = g.createProgram();
      for (const [t, s] of [[g.VERTEX_SHADER, '#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}'], [g.FRAGMENT_SHADER, frag]]) { const x = g.createShader(t); g.shaderSource(x, s); g.compileShader(x); if (!g.getShaderParameter(x, g.COMPILE_STATUS)) console.log(g.getShaderInfoLog(x)); g.attachShader(pr, x); }
      g.linkProgram(pr); g.useProgram(pr); g.viewport(0, 0, w, h); g.uniform2f(g.getUniformLocation(pr, 'R'), w, h);
    }, [frag, W * AA, H * AA]);
    for (let i = 0; i < j.frames.length; i++) {
      const url = await page.evaluate(p => { for (const [k, v] of Object.entries(p)) { const l = g.getUniformLocation(pr, k); if (Array.isArray(v)) g['uniform' + v.length + 'f'](l, ...v); else g.uniform1f(l, v); } g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT); g.drawArrays(g.TRIANGLES, 0, 3); return g.canvas.toDataURL('image/png'); }, j.frames[i]);
      writeFileSync(join(out, `${'ab'[j.who]}-${String(i).padStart(2, '0')}.png`), Buffer.from(url.split(',')[1], 'base64'));
    }
  }));
  console.log('кадров', jobs[0].frames.length * 2, 'за', Math.round((Date.now() - started) / 1000), 'с'); await browser.close();
})();
