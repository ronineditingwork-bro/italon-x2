"""Биги и Беня для новогоднего слоя: python3 puppet.py Bigi.png Benya.png out/
Оживляет два рисунка владельца: пиксели лап, головы и хвоста поворачиваются вокруг суставов с плавным переходом, без разрезов.
Порядок и число кадров обязаны совпадать с ANIM в site/js/winter.mjs. Сборка листов — pack.py."""
import sys, os
from math import sin, cos, pi, radians, exp, hypot
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
bigi_png, benya_png, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
SIZE, SS, CELL, GROUND = 360, 3, 1240, .3 / 3.9     # кадр, запас резкости, сторона кадра в пикселях рисунка, высота «земли» над низом кадра
INK, ORANGE, ICE = (92, 32, 20), (255, 158, 44), (150, 186, 210)

def load(p):                          # вокруг рисунка остался почти невидимый ореол — срезаем
    m = Image.open(p).convert('RGBA'); m.putalpha(m.getchannel('A').point(lambda v: 255 if v > 140 else 0)); return m
def spiral(d, x, y, r): d.line([(x + r * t / 40 * cos(t / 40 * 4.4 * pi), y + r * t / 40 * sin(t / 40 * 4.4 * pi)) for t in range(41)], fill=INK, width=8, joint='curve')
def santa(m, x, y, tilt):             # колпак поверх макушки (x, y); дальше он движется вместе с головой
    c, k = cos(radians(tilt)), sin(radians(tilt)); at = lambda px, py: (x + px * c - py * k, y + px * k + py * c); d = ImageDraw.Draw(m)
    def curve(*q):
        out = []
        for a, b, e in zip(q[::2], q[1::2], q[2::2]): out += [tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * b[i] + t * t * e[i] for i in (0, 1)) for t in (j / 14 for j in range(15))]
        return [at(*v) for v in out]
    def dot(px, py, r, f): u, v = at(px, py); d.ellipse((u - r, v - r, u + r, v + r), fill=f)
    cone = curve((92, 0), (74, -128), (-14, -142), (-104, -150), (-132, -70), (-96, -96), (-74, -78), (-86, -40), (-92, 0)); d.polygon(cone, fill=(222, 38, 44)); d.line(cone + cone[:2], fill=INK, width=14, joint='curve')
    d.line(curve((-20, -104), (-58, -108), (-76, -78)), fill=INK, width=8, joint='curve'); dot(-134, -62, 37, INK); dot(-134, -62, 25, (255, 252, 246))
    band = [(t, -10 + 10 * (t / 96) ** 2) for t in range(-96, 97, 4)]; [dot(*v, 34, INK) for v in band]; [dot(*v, 22, (255, 252, 246)) for v in band]; return m
bigi, benya = load(bigi_png), load(benya_png)

# лица: у Биги глаза всегда смеются, у Бени открыты; недостающее дорисовано поверх
def benya_face(kind):
    m = benya.copy(); d = ImageDraw.Draw(m)
    for x, y in ((147, 331), (271, 346)):
        d.ellipse((x - 27, y - 29, x + 27, y + 29), fill=ORANGE)
        if kind == 'dizzy': spiral(d, x, y, 27)
        else: d.arc((x - 30, y - 16, x + 30, y + 40), 200, 340, fill=INK, width=11)
    return m
bigi_dizzy = bigi.copy(); d = ImageDraw.Draw(bigi_dizzy)
for x, y, a in ((322, 357, -6), (475, 331, -14)): d.ellipse((x - 41, y - 22, x + 41, y + 20), fill=ORANGE); spiral(d, x, y - 3, 28)
flip = lambda m: m.transpose(Image.FLIP_LEFT_RIGHT)
# стоящий Биги: тело Бени, голова и ошейник Биги
def bigi_stand():
    body = flip(benya); ImageDraw.Draw(body).polygon([(420, 0), (836, 0), (836, 468), (735, 476), (655, 505), (505, 495), (472, 474), (448, 440), (420, 430)], fill=(0, 0, 0, 0))
    k = Image.new('L', bigi.size); ImageDraw.Draw(k).polygon([(100, 100), (650, 100), (650, 440), (560, 508), (552, 548), (518, 606), (446, 616), (380, 610), (318, 590), (290, 562), (252, 548), (150, 500)], fill=255)
    h = Image.new('RGBA', bigi.size); h.paste(bigi, mask=Image.fromarray(np.minimum(np.array(k), np.array(bigi.getchannel('A'))))); s = .97
    h = h.resize((round(700 * s), round(1024 * s)), Image.LANCZOS); body.alpha_composite(h, (round(610 - 425 * s), round(528 - 575 * s)) if 528 > 575 * s else (round(610 - 425 * s), 0), (0, max(0, round(575 * s - 528)))); return body

step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
class Puppet:
    """Точки рисунка (с шагом в полпикселя) и вес каждого сустава в каждой точке."""
    def __init__(s, img, sit):
        m = img.resize((img.width * 2, img.height * 2), Image.BICUBIC); a = np.array(m); y, x = np.nonzero(a[..., 3] > 128); s.rgb = a[y, x, :3]; x, y = x / 2, y / 2; s.p = np.stack([x, y], 1); s.sit = sit
        if sit:
            s.head = 1 - step(520, 630, y); s.neck = (425, 590); s.tail = (1 - step(150, 240, x)) * step(540, 575, y) * (1 - step(770, 800, y)); s.root = (215, 650); s.hip = (390, 900); s.legs = {}; z = np.zeros(len(x))
        else:
            top = y < 470; s.head = np.where(top, x > 356, (1 - step(470, 580, y)) * step(380, 425, x)); s.neck = (600, 500); s.tail = np.where(top, x <= 356, (1 - step(490, 560, y)) * (1 - step(335, 380, x))); s.root = (235, 520); s.hip = (225, 680); s.legs = {}; z = np.full(len(x), 2.); z[s.tail > .3] = 1; front = 592 + .13 * np.clip(y - 730, 0, 200); back = 311 - .2 * np.clip(y - 690, 0, 100); belly = 682 + (x - 320) * .38      # границы между лапами и линия живота
            for n, x0, x1, hip, knee, order in (('HF', back, 440, (365, 705), (356, 800), 0), ('FF', front, 760, (655, 680), (665, 800), 0), ('HN', 90, back, (230, 670), (190, 795), 3), ('FN', 462, front, (527, 680), (520, 805), 3)):
                soft = step(x0 - 45, x0 + 15, x) * (1 - step(x1 - 15, x1 + 45, x)); hard = (x >= x0) & (x < x1); k = step(725, 760, y)
                w = step(belly + 4, belly + 75, y) * hard if n == 'HF' else step(600, 750, y) * (soft * (1 - k) + hard * k); s.legs[n] = (w, step(-45, 45, y - knee[1]) * hard, hip, knee); z[(w > .5) & hard] = order
        s.order = np.argsort(z, kind='stable'); s.top = np.abs(s.p - ((352, 226) if sit else (585, 208))).sum(1).argmin()      # макушка — под снежную шапку
    def pose(s, pitch=0, head=0, nod=(0, 0), tail=0, sx=1, sy=1, air=0, HN=(0, 0), HF=(0, 0), FN=(0, 0), FF=(0, 0), ball=False, cap=False):
        """Градусы. Лапы: (бедро, колено), + вперёд; pitch и head: + нос вниз; nod — сдвиг головы; air — высота над землёй."""
        P = s.p.copy()
        def turn(w, c, deg):
            a = np.radians(deg) * w; q = P - c; P[:, 0] = c[0] + q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a); P[:, 1] = c[1] + q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)
        given = dict(HN=HN, HF=HF, FN=FN, FF=FF)
        for n, (w, k, hip, knee) in s.legs.items(): turn(k, knee, -given[n][1]); turn(w, hip, -given[n][0] - (pitch if n[0] == 'H' else 0))
        turn(s.head, s.neck, head - .85 * pitch); P[:, 0] += s.head * nod[0]; P[:, 1] += s.head * nod[1]; turn(s.tail, s.root, tail); turn(1, s.hip, pitch)
        P = (P - s.hip) * (sx, sy); low = P[:, 1].max(); mid = 170 if not s.sit else -35; k = SIZE * SS / CELL
        P[:, 0] = (P[:, 0] - mid * cos(radians(pitch))) * k + SIZE * SS / 2; P[:, 1] = (P[:, 1] - low - air) * k + SIZE * SS * (1 - GROUND)
        N = SIZE * SS; buf = np.zeros((N, N, 4), np.uint8); q = np.rint(P[s.order]).astype(int); ok = ((q >= 0) & (q < N)).all(1); q = q[ok]; buf[q[:, 1], q[:, 0], :3] = s.rgb[s.order][ok]; buf[q[:, 1], q[:, 0], 3] = 255
        im = Image.fromarray(buf); fill = Image.fromarray(buf).filter(ImageFilter.MaxFilter(3)); close = fill.getchannel('A').filter(ImageFilter.MinFilter(3)); fill.putalpha(close); fill.alpha_composite(im); im = fill   # растянутые места: закрыть просветы
        d = ImageDraw.Draw(im)
        def snow(x, y, blobs):
            for grow, c in ((7, ICE), (0, (255, 255, 255))):
                for bx, by, rx, ry in blobs: d.ellipse((x + bx - rx - grow, y + by - ry - grow, x + bx + rx + grow, y + by + ry + grow), fill=c)
        if ball: paws = P[(s.legs['FN'][1] > .99) & (s.p[:, 1] > 860) | (s.legs['FF'][1] > .99) & (s.p[:, 1] > 850)].mean(0); snow(paws[0] + 14, paws[1] - 48, [(0, 0, 52, 52)])
        if cap: snow(*(P[s.top] + (0, 6)), [(-58, 4, 44, 26), (54, 6, 46, 26), (0, -10, 66, 38), (-8, -38, 34, 24)])
        return im.resize((SIZE, SIZE), Image.BOX)

T = 2 * pi
def run(t):                           # галоп: сжался — вытянулся
    a = t * T; s, c = sin(a), cos(a); return dict(pitch=6 * s, head=-4 * s, air=70 * max(0, -c) + 8, tail=10 * s, sx=1 - .05 * c, sy=1 + .04 * c, FN=(-48 * c + 6, -34 * max(0, s)), FF=(-48 * cos(a - .55) + 6, -34 * max(0, sin(a - .55))), HN=(44 * c, -30 * max(0, -s)), HF=(44 * cos(a - .45), -30 * max(0, -sin(a - .45))))
def throw(t):                         # встал на задние со снежком в лапах — и швырнул
    p, f, h, kw = [(-18, 30, 0, {}), (-36, 46, 4, {}), (-48, 40, 6, {}), (-54, 34, 10, dict(sx=1.04, sy=.96)), (-44, 58, -4, dict(sx=.97, sy=1.04)), (-30, 62, -6, {}), (-16, 40, -2, {}), (-6, 18, 0, {})][round(t * 8)]
    return dict(pitch=p, head=h, FN=(f, 14), FF=(f + 8, 14), ball=t < .6, tail=-p * .3) | kw
def hit(t):                           # снежок в лоб: присел, на макушке сугроб, глаза-спирали
    k = exp(-3.5 * t); o = sin(t * T * 1.5); return dict(sx=1 + .12 * k, sy=1 - .17 * k, head=-16 * k + 8 * o * (1 - k), nod=(10 * o, 14 * k), tail=12 * o, cap=True, FN=(16 * k, 0), FF=(22 * k, 0), HN=(-14 * k, 0), HF=(-18 * k, 0))
def jump(t):
    return [dict(sx=1.08, sy=.84, FN=(12, -20), FF=(16, -20), HN=(10, -18), HF=(12, -18)), dict(pitch=-24, FN=(38, -40), FF=(48, -34), HN=(-34, 0), HF=(-40, 0), tail=14, sy=1.05, head=-4), dict(pitch=12, FN=(38, 0), FF=(46, 0), HN=(-20, -30), HF=(-28, -30), tail=-16), dict(sx=1.1, sy=.82, FN=(18, 0), FF=(24, 0), HN=(-12, 0), HF=(-16, 0))][round(t * 4)]
def laugh(t):
    a = t * T; return dict(sx=1 - .025 * sin(2 * a), sy=1 + .04 * sin(2 * a), head=7 * sin(a), nod=(0, -9 * sin(2 * a)), tail=16 * sin(2 * a), FN=(26 * max(0, sin(a)), -30 * max(0, sin(a))))
def dance(t):                         # скачет на задних и машет передними
    a = t * T; s = sin(a); return dict(pitch=-50 + 5 * s, head=9 * s, air=46 * abs(s), sy=1 + .04 * cos(2 * a), tail=16 * sin(2 * a), FN=(30 + 30 * s, 12), FF=(38 - 30 * s, 12), HN=(14 * s, 0), HF=(-14 * s, 0))
on_sit = lambda m: santa(m.copy(), 350, 232, -10)
on_benya = lambda m: santa(flip(m), 590, 214, 8)
sit, stand = Puppet(on_sit(bigi), True), Puppet(santa(bigi_stand(), 537, 194, -10), False); usual, happy, dizzy = (Puppet(on_benya(m), False) for m in (benya, benya_face('happy'), benya_face('dizzy')))
CAST = {'a': {hit: Puppet(on_sit(bigi_dizzy), True), laugh: sit, None: stand}, 'b': {hit: dizzy, laugh: happy, dance: happy, None: usual}}
def play(who):
    i = 0
    for f, n in ((run, 10), (throw, 8), (hit, 8), (jump, 4), (laugh, 8), (dance, 10)):
        for j in range(n): CAST[who].get(f, CAST[who][None]).pose(**f(j / n)).save(f'{out}/{who}-{i:02d}.png'); i += 1
if os.fork(): play('a'); sys.exit(os.waitstatus_to_exitcode(os.wait()[1]))
play('b')
