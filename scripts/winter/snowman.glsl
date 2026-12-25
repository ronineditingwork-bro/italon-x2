#version 300 es
// Снеговики новогоднего слоя: модель и свет (raymarching по полям расстояний). Рендерит scripts/winter/render.cjs.
precision highp float;
uniform vec2 R; uniform float who, lean, sy, lift, yaw, headTilt, nod, turn, elbow, ball, lidL, lidR, lidTilt, pupil, open, smile, wide, flop, T, dizzy, face;
uniform vec3 headO, footL, footR, handL, handR; uniform vec2 look;
out vec4 O;
const float PI = 3.14159265;
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float smin(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float ell(vec3 p, vec3 r) { float a = length(p / r), b = length(p / (r * r)); return a * (a - 1.) / max(b, 1e-4); }
float cap(vec3 p, vec3 a, vec3 b, float r1, float r2) { vec3 q = p - a, d = b - a; float h = clamp(dot(q, d) / dot(d, d), 0., 1.); return length(q - d * h) - mix(r1, r2, h); }
float tor(vec3 p, float r, float t) { return length(vec2(length(p.xz) - r, p.y)) - t; }
float hash(vec3 p) { p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z); }

// материалы: 1 снег, 2 валенки, 3 варежки, 4 шапка, 5 опушка/помпон, 6 шарф, 7 нос, 8 глаз, 9 пуговицы, 10 брови
vec3 headP, eyeL, eyeR, bodyP;               // координаты точки в осях головы и глаз — для раскраски
vec2 add(vec2 a, float d, float m) { return d < a.x ? vec2(d, m) : a; }

vec3 toBody(vec3 p) {
  p.y -= lift; p.xy = rot(-lean) * p.xy;
  p.y /= sy; p.xz *= sqrt(sy);
  p.xz = rot(yaw) * p.xz; return p;
}
float boot(vec3 p, vec3 f) {
  p -= vec3(0., f.y, f.x); p.yz = rot(f.z) * p.yz;
  float d = cap(p, vec3(0, .17, 0), vec3(0, .42, -.02), .15, .17);
  return smin(d, ell(p - vec3(0, .115, .13), vec3(.165, .125, .27)), .12);
}
vec2 map(vec3 w) {
  vec3 p = toBody(w); bodyP = p; bool A = who < .5; vec2 r = vec2(1e3, 0.);
  // голова
  vec3 neck = A ? vec3(0, 1.38, 0) : vec3(0, 1.88, 0);
  vec3 h = p - neck - headO; h.xy = rot(-headTilt) * h.xy; h.yz = rot(-nod) * h.yz; h.xz = rot(turn) * h.xz;
  h.y -= A ? .5 : .46; headP = h;
  float head = A ? ell(h, vec3(.66, .58, .6)) : ell(h, vec3(.5, .58, .49));
  if (A) head = smin(head, ell(h - vec3(0, -.24, .1), vec3(.6, .32, .5)), .2); else head = smin(head, ell(h - vec3(0, -.3, .06), vec3(.42, .3, .42)), .2);
  float ck = .3 * (A ? 1.12 : .95);                                                                     // щёки
  head = smin(head, min(length(h - vec3(ck, -.2 + smile * .04, .4)), length(h - vec3(-ck, -.2 + smile * .04, .4))) - (.15 + smile * .025), .14);
  vec2 m = vec2(h.x / wide, h.y + .3 + (A ? 0. : .04)); float up = .10 * smile * m.x * m.x * 9., lo = up - open * sqrt(max(0., 1. - m.x * m.x * 11.)) ; // рот
  float inM = smoothstep(.015, -.03, max(max(m.y - up, lo - m.y), abs(m.x) - .3)) * step(0., h.z);
  head += inM * .06;
  r = add(r, head, 1.);
  // тело
  float b;
  if (A) { b = ell(p - vec3(0, .92, 0), vec3(.8, .68, .74)); }
  else { b = smin(ell(p - vec3(0, .82, 0), vec3(.62, .56, .58)), ell(p - vec3(0, 1.45, 0), vec3(.44, .45, .41)), .14); }
  float sx = A ? .62 : .38, shY = A ? 1.2 : 1.5;
  vec3 s1 = vec3(sx, shY, .05), s2 = vec3(-sx, shY, .05);
  vec3 e1 = mix(s1, handR, .5) + vec3(.12, -elbow, -.05), e2 = mix(s2, handL, .5) + vec3(-.12, -elbow, -.05);
  b = smin(b, smin(cap(p, s1, e1, .13, .105), cap(p, e1, handR, .105, .1), .05), .12);
  b = smin(b, smin(cap(p, s2, e2, .13, .105), cap(p, e2, handL, .105, .1), .05), .12);
  float hipX = A ? .33 : .25;
  b = smin(b, cap(p, vec3(hipX, .5, 0), vec3(hipX, footR.y + .38, footR.x), .17, .13), .1);
  b = smin(b, cap(p, vec3(-hipX, .5, 0), vec3(-hipX, footL.y + .38, footL.x), .17, .13), .1);
  b += (noise(p * 9.) - .5) * .012;
  r = add(r, b, 1.);
  r = add(r, min(boot(p - vec3(hipX, 0, 0), footR), boot(p - vec3(-hipX, 0, 0), footL)), 2.);
  // варежки
  for (int i = 0; i < 2; i++) { vec3 c = i == 0 ? handR : handL, e = i == 0 ? e1 : e2; vec3 d = normalize(c - e); float s = i == 0 ? -1. : 1.;
    vec3 k = p - c - d * .1; float g = length(k) - .17; g = smin(g, length(k - vec3(s * .13, .07, .08)) - .075, .06);
    g = min(g, cap(p, c - d * .06, c - d * .01, .15, .15) ); r = add(r, g, 3.); }
  if (ball > .5) r = add(r, length(p - handR - normalize(handR - e1) * .2 - vec3(0, .17, .06)) - .2 + (noise(p * 14.) - .5) * .02, 1.);
  // глаза: большие, посажены в голову; веки — снежная скорлупа поверх
  float ex = A ? .235 : .195, ey = A ? .05 : .07, ez = A ? .46 : .375; vec3 er = A ? vec3(.225, .275, .165) : vec3(.19, .27, .155);
  eyeR = (h - vec3(ex, ey, ez)) / er; eyeL = (h - vec3(-ex, ey, ez)) / er;
  float dR = ell(h - vec3(ex, ey, ez), er), dL = ell(h - vec3(-ex, ey, ez), er);
  r = add(r, min(dR, dL), 8.);
  float cR = dot(eyeR.xy, vec2(-lidTilt, 1.)) - lidR, cL = dot(eyeL.xy, vec2(lidTilt, 1.)) - lidL;
  r = add(r, max(dR - .022, -cR * .15), 1.); r = add(r, max(dL - .022, -cL * .15), 1.);
  // брови
  for (int i = 0; i < 2; i++) { float s = i == 0 ? 1. : -1.; float bl = (i == 0 ? lidR : lidL); vec3 c = vec3(s * ex, ey + er.y + .015 + .05 * clamp(bl - .6, 0., 1.), ez + .07);
    r = add(r, cap(h, c + vec3(-.11, -s * -.11 * lidTilt * .9, .05), c + vec3(.11, s * .11 * lidTilt * .9, .05) , .03, .03), 10.); }
  // нос-морковка
  vec3 n = h - vec3(0, A ? -.12 : -.1, A ? .57 : .46);
  float nl = A ? .3 : .5; float bend = A ? 0. : .12 * sin(n.z * 5.); n.y -= bend;
  r = add(r, cap(n, vec3(0), vec3(0, A ? .02 : -.02, nl), A ? .12 : .095, A ? .06 : .03) + sin(n.z * 60.) * .003, 7.);
  // шапки
  if (A) { vec3 c = h; c.xy = rot(.12) * c.xy; c.yz = rot(.2) * c.yz; c.y -= .27;
    float k = max(ell(c + vec3(0, .1, .04), vec3(.66, .62, .63)), -(c.y - .1)); k += sin(atan(c.x, c.z) * 34.) * .006;
    k = smin(k, ell(c - vec3(-.06 - flop * .1, .6, -.05), vec3(.2, .2, .2)), .16);
    r = add(r, k, 4.); vec3 t = c - vec3(0, .15, -.03); t.x *= .95; r = add(r, max(tor(t * vec3(1, .8, 1), .6, .1), -10.) + sin(atan(t.x, t.z) * 40.) * .008, 5.);
    vec3 q = c - vec3(-.14 - flop * .22, .8 - abs(flop) * .06, -.08); r = add(r, length(q) - .19 + (noise(q * 22.) - .5) * .06, 5.); }
  else { vec3 c = h; c.xy = rot(-.08) * c.xy; c.yz = rot(.2) * c.yz; c.y -= .34;
    float k = ell(c - vec3(0, .12, -.03), vec3(.5, .36, .49)); k = max(k, -c.y); r = add(r, k, 4.);
    vec3 t = c - vec3(0, .1, -.02); float f = tor(t * vec3(1, .62, 1), .45, .11); 
    f = smin(f, ell(c - vec3(0, .2, .4), vec3(.33, .19, .12)), .08);
    for (int i = 0; i < 2; i++) { float s = i == 0 ? 1. : -1.; vec3 q = c - vec3(s * .5, .06, -.04); q.xy = rot(s * (-.25 - flop)) * q.xy; f = min(f, ell(q - vec3(0, -.27, 0), vec3(.11, .33, .2))); }
    f += (noise(c * 16.) - .5) * .06 + (noise(c * 34.) - .5) * .025; r = add(r, f, 5.); }
  // шарф у длинного, пуговицы у круглого
  if (!A) { vec3 c = p - vec3(0, 1.8, .0); c.xy = rot(-.06) * c.xy; float s = tor(c * vec3(1, .75, 1), .31, .1);
    vec3 a = vec3(-.2, 1.77, -.22), q = p - a; float u = clamp(-q.z / .95, 0., 1.);
    vec3 e = a + vec3(-.08, .1 * sin(T + 1.) + flop * .3, -.85); vec3 z = p; z.y -= sin(T - u * 5.) * .1 * u; 
    vec3 g = z - a, d = e - a; float hh = clamp(dot(g, d) / dot(d, d), 0., 1.); vec3 o = g - d * hh; float tail = length(max(abs(o) - vec3(.02, .1 + .03 * hh, .0), 0.)) - .045;
    r = add(r, min(s, tail) + sin((p.x + p.y) * 60.) * .004, 6.); }
  else for (int i = 0; i < 3; i++) { float y = .62 + float(i) * .24; vec3 c = vec3(0, y, .74 * sqrt(max(0., 1. - pow((y - .92) / .68, 2.)))); r = add(r, ell(p - c, vec3(.07, .07, .045)), 9.); }
  r.x *= .72 * min(1., sy); return r;
}
vec3 nrm(vec3 p) { vec2 e = vec2(.0015, 0); return normalize(vec3(map(p + e.xyy).x - map(p - e.xyy).x, map(p + e.yxy).x - map(p - e.yxy).x, map(p + e.yyx).x - map(p - e.yyx).x)); }
float shadow(vec3 p, vec3 l) { float s = 1., t = .04; for (int i = 0; i < 26; i++) { float d = map(p + l * t).x; s = min(s, 9. * d / t); t += clamp(d, .03, .2); if (s < .01 || t > 3.) break; } return clamp(s, 0., 1.); }
float ao(vec3 p, vec3 n) { float o = 0., s = 1.; for (int i = 1; i < 6; i++) { float h = .06 * float(i); o += (h - map(p + n * h).x / .72) * s; s *= .72; } return clamp(1. - 1.25 * o, 0., 1.); }

void main() {
  vec2 uv = (gl_FragCoord.xy - vec2(.5 * R.x, 0.)) / R.y * 3.95; uv.y -= .3;            // земля — на 0,28 выше низа кадра
  vec3 ro = vec3(uv.x * .82, uv.y * .82 + .27, 9.), rd = normalize(vec3(uv.x, uv.y, 0.) - ro);
  float t = 5.5; vec2 h; bool hit = false;
  for (int i = 0; i < 150; i++) { h = map(ro + rd * t); if (h.x < .0012) { hit = true; break; } t += h.x; if (t > 13.) break; }
  if (!hit) { O = vec4(0); return; }
  vec3 p = ro + rd * t, n = nrm(p); map(p); vec3 hp = headP, eL = eyeL, eR = eyeR, bp = bodyP; float id = h.y; bool A = who < .5;
  vec3 alb = vec3(.80, .87, .96); float rough = 1., sss = 1., spec = .06;
  if (id < 1.5) { // снег: румянец и рот
    float ck = .3 * (A ? 1.12 : .95); vec3 q = hp; q.x = abs(q.x); float bl = smoothstep(.19, .02, length(q - vec3(ck + .03, -.17, .5)));
    alb = mix(alb, vec3(.98, .55, .52), bl * .5);
    vec2 m = vec2(hp.x / wide, hp.y + .3 + (A ? 0. : .04)); float up = .10 * smile * m.x * m.x * 9., lo = up - open * sqrt(max(0., 1. - m.x * m.x * 11.));
    float in1 = max(max(m.y - up, lo - m.y), abs(m.x) - .3);
    if (hp.z > .1 && min(lidL, lidR) < -.3) { bool rt = hp.x > 0.; vec3 e = rt ? eR : eL; if ((rt ? lidR : lidL) < -.3) alb = mix(alb, vec3(.10, .08, .12), smoothstep(.09, .05, abs(e.y - .22 + e.x * e.x * .55)) * step(abs(e.x), .78) * step(length(e), 1.5)); }
    if (hp.z > .1 && length(hp) < .75) { 
      float ln = smoothstep(.02, .008, abs(m.y - up)) * step(abs(m.x), .31) ; alb = mix(alb, vec3(.22, .08, .10), ln * .85);
      if (in1 < 0. && open > .02) { alb = vec3(.23, .035, .06); sss = 0.;
        alb = mix(alb, vec3(.93, .34, .38), smoothstep(.0, .025, .10 - length((m - vec2(0., up - open * .92)) * vec2(.62, 1.1))));
        if (m.y > up - .055 && open > .09 && abs(m.x) < .22) alb = vec3(.97, .97, .95); } }
  } else if (id < 2.5) { alb = mix(vec3(.30, .28, .29), vec3(.40, .37, .37), noise(bp * 30.)); sss = .0; if (A) alb *= vec3(1.25, 1.02, .85); }
  else if (id < 3.5) { alb = A ? vec3(.98, .60, .10) : vec3(.80, .09, .10); alb *= .88 + .12 * sin(bp.y * 90.); sss = .25; }
  else if (id < 4.5) { alb = A ? vec3(.03, .42, .50) : vec3(.40, .20, .11); if (A) alb = mix(alb, vec3(.95, .93, .88), smoothstep(.0, .02, .045 - abs(hp.y - .64 - .02 * sin(atan(hp.x, hp.z) * 16.)))); sss = .2; if (!A) spec = .25; }
  else if (id < 5.5) { alb = A ? vec3(.98, .72, .18) : vec3(.88, .77, .62); if (A && hp.y < .72) alb = vec3(.05, .52, .60); sss = .45; }
  else if (id < 6.5) { alb = fract((bp.x * .7 - bp.z + bp.y * .2) * 3.2) > .72 ? vec3(.96, .90, .82) : vec3(.80, .08, .10); sss = .25; }
  else if (id < 7.5) { alb = vec3(1., .42, .06) * (.88 + .12 * sin(hp.z * 55.)); sss = .5; spec = .25; }
  else if (id < 8.5) { vec3 e = hp.x > 0. ? eR : eL; vec2 q = e.xy * vec2(.82, 1.) - look; float d = length(q); alb = vec3(.97, .97, .98); sss = 0.; spec = 1.; rough = 0.;
    if (dizzy > .5) { float a = atan(q.y, q.x); float sp = sin(d * 24. - a * 1. + T * 2.); alb = mix(vec3(.12, .16, .24), alb, smoothstep(-.3, .3, sp)); if (d > .85) alb = vec3(.97); }
    else { vec3 ir = A ? vec3(.10, .48, .78) : vec3(.20, .55, .22); float a = atan(q.y, q.x); float k = pupil * 1.62;
      vec3 c = mix(ir * 1.55, ir * .5, smoothstep(k * .5, k, d)) * (.88 + .12 * sin(a * 23.)); c *= 1. + .9 * smoothstep(.1, -.45, q.y);
      alb = mix(alb, c * .9, smoothstep(k + .03, k - .03, d)); alb = mix(alb, ir * .16, smoothstep(.05, .0, abs(d - k)) * .8); alb = mix(alb, vec3(.012), smoothstep(pupil + .03, pupil - .03, d)); } }
  else if (id < 9.5) { alb = vec3(.05, .05, .06); sss = 0.; spec = .6; }
  else { alb = A ? vec3(.10, .26, .32) : vec3(.27, .14, .08); sss = 0.; }

  vec3 L = normalize(vec3(-.55, .85, .75)), V = -rd; float sh = shadow(p + n * .012, L), a = ao(p, n);
  float nl = dot(n, L), dif = mix(max(nl, 0.), clamp((nl + .45) / 1.45, 0., 1.), sss) ; float s2 = mix(sh, .45 + .55 * sh, sss * .55);
  vec3 col = alb * (vec3(1.32, 1.18, 1.0) * dif * s2 * 1.12
    + mix(vec3(.42, .40, .46), vec3(.52, .66, .92), .5 + .5 * n.y) * a * .5                 // небо и отражённый от снега свет
    + vec3(.30, .36, .50) * clamp(-n.y * .6 + .2, 0., 1.) * a * .5);
  if (id < 1.5) col += vec3(.16, .30, .55) * sss * pow(1. - clamp(nl * .5 + .5, 0., 1.), 1.5) * .42 * a;   // холодное подповерхностное рассеяние
  float fr = pow(1. - max(dot(n, V), 0.), 3.); vec3 rim = normalize(vec3(.8, .45, -.65));
  col += (vec3(.75, .88, 1.) * max(dot(n, rim), 0.) * fr * 1.5 + fr * .10) * a * mix(.6, 1., sss);
  vec3 H = normalize(L + V); col += spec * pow(max(dot(n, H), 0.), mix(180., 24., rough)) * sh * vec3(1., .97, .92);
  if (id > 7.5 && id < 8.5 && dizzy < .5) { vec3 e = hp.x > 0. ? eR : eL; vec2 q = e.xy * vec2(.82, 1.) - look * .8;       // блики в глазах
    col = mix(col, vec3(1.15), smoothstep(.17, .13, length(q - vec2(-.20, .27)))); col = mix(col, vec3(1.), .75 * smoothstep(.085, .06, length(q - vec2(.2, -.2)))); }
  if (id < 1.5) { float g = hash(floor(bp * 70.)); col += step(.992, g) * .28 * max(nl, 0.); }                              // искры снега
  col = col * (1. + col * .12) / (1. + col * .42); col = pow(clamp(col, 0., 1.), vec3(1. / 2.2)); col = mix(col, col * col * (3. - 2. * col), .28);
  O = vec4(col, 1.);
}
