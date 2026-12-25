"""Кадры снеговиков для новогоднего слоя из модели Blender (Пухлик и Длинный).
pip install bpy; python3 -I render.py master.blend out/ [a|b] [номера кадров через запятую] [размер]
Порядок и число кадров ANIM обязаны совпадать с ANIM в site/js/winter.mjs. Сборка листов — pack.py."""
import sys, re, math
from math import sin, cos, pi, sqrt
import bpy
from mathutils import Matrix, Vector

src, out = sys.argv[1], sys.argv[2]
who = sys.argv[3] if len(sys.argv) > 3 else 'a'
only = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[4] else None
SIZE = int(sys.argv[5]) if len(sys.argv) > 5 else 360
CELL, GROUND = 4.9, 0.42             # сторона кадра в единицах модели и высота «земли» над его низом
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
S = bpy.context.scene; D = bpy.data
P, BIG, HEADM = ('PUHLIK', True, 'Big round head') if who == 'a' else ('DLINY', False, 'Tall head')
root = next(o for o in D.objects if o.type == 'EMPTY' and o.name.startswith(P + ' —'))
for o in list(D.objects):            # второй герой в кадре не нужен
    r = o
    while r.parent: r = r.parent
    if r is not root and o.type not in ('LIGHT', 'CAMERA'): D.objects.remove(o)
root.location = (0, 0, 0); root.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
head, armL, armR, footL, footR = (D.objects[f'{P} | {n}'] for n in ('HEAD', 'ARM L', 'ARM R', 'FOOT L', 'FOOT R'))
named = lambda n: [o for o in D.objects if re.sub(r'\.\d+$', '', o.name) == n]

def keep(o, parent):                 # сменить родителя, не сдвинув объект
    m = o.matrix_world.copy(); o.parent = parent; o.matrix_parent_inverse = Matrix(); bpy.context.view_layer.update(); o.matrix_basis = parent.matrix_world.inverted() @ m
def new(name, data, parent, like=None):
    o = D.objects.new(name, data); S.collection.objects.link(o); o.parent = parent
    if like: o.matrix_parent_inverse = like.matrix_parent_inverse.copy(); o.matrix_basis = like.matrix_basis.copy()
    return o
def material(name, color, rough=.6):
    m = D.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; return m

# в исходной модели левая подошва привязана к правой ноге
for sole in named('Felt sole'): keep(sole, min((footL, footR), key=lambda f: (f.matrix_world.translation - sole.matrix_world.translation).length))
# шапка — отдельной группой, чтобы подпрыгивала с запозданием
hat = D.objects.new('hat', None); S.collection.objects.link(hat); hat.parent = head; hat.location = (0, 0, .38 if BIG else .5); bpy.context.view_layer.update()
HAT = ('Soft rib-knit crown', 'Thick folded knit cuff', 'Cuff knit rib', 'V-shaped knit stitch', 'Pompom', 'Suede crown', 'Plush front brow', 'Soft fur ear flap', 'Suede flap lining', 'Ear flap tie')
for o in list(D.objects):
    if o.name.startswith(('Pompom fine', 'Fur fiber', 'Fluffy fiber')): D.objects.remove(o)      # редкие трубочки вместо меха — ниже настоящий мех
    elif any(o.name.startswith(n) for n in HAT) and o.parent is head: keep(o, hat)
def fur(o, n, length, color):
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(material('fur', color, .8))
    o.modifiers.new('fur', 'PARTICLE_SYSTEM'); st = o.particle_systems[0].settings
    st.type = 'HAIR'; st.count = n; st.hair_length = length; st.use_advanced_hair = True; st.brownian_factor = length * .5; st.child_type = 'SIMPLE'; st.rendered_child_count = 12; st.child_length = 1; st.roughness_2 = .06; st.child_radius = .05
    st.root_radius = 1.4; st.tip_radius = .2; st.radius_scale = .008; o.show_instancer_for_render = True
for o in list(D.objects):
    if o.name.startswith('Pompom'): fur(o, 1500, .10, (.95, .55, .06))
    if o.name.startswith(('Plush front brow', 'Soft fur ear flap')): fur(o, 1500, .10, (.42, .22, .11))

# мимика -----------------------------------------------------------------------------------------
snow = D.objects[HEADM].data.materials[0]; hm = D.objects[HEADM]
dark, red, tongue, teeth, coal = material('mouth', (.10, .012, .02), .7), None, material('tongue', (.85, .16, .17), .45), material('teeth', (.95, .94, .9), .3), material('lash', (.02, .015, .03), .5)
whites = sorted(named('Glossy eye white'), key=lambda o: o.matrix_world.translation.x)
def bounds(o): c = [Vector(v) for v in o.bound_box]; return Vector([min(v[i] for v in c) for i in range(3)]), Vector([max(v[i] for v in c) for i in range(3)])
def curve(name, pts, r, mat, like):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4; c.use_fill_caps = True; s = c.splines.new('POLY'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    c.materials.append(mat); return new(name, c, like.parent, like)
eyes = []
for w in whites:
    lo, hi = bounds(w); mid, rad = (lo + hi) / 2, (hi - lo) / 2; at = lambda x, z, k: mid + Vector((x * rad.x, -sqrt(max(0, 1 - x * x - z * z)) * rad.y * k, z * rad.z))
    centre = w.matrix_world.translation
    parts = [o for n in ('Dark iris limbal ring', 'Radiant iris', 'Glossy pupil', 'Large eye glint', 'Small eye glint') for o in [min(named(n), key=lambda o: (o.matrix_world.translation - centre).length)]]
    avg = sum(w.matrix_basis.to_scale()) / 3
    arc = curve('closed', [at(-.72 + 1.44 * i / 20, .28 - .75 * (-.72 + 1.44 * i / 20) ** 2, 1.36) for i in range(21)], .024 / avg, coal, w)
    spiral = curve('spiral', [at(.86 * i / 90 * cos(i / 90 * 5 * pi), .86 * i / 90 * sin(i / 90 * 5 * pi), 1.06) for i in range(91)], .021 / avg, coal, w)
    lid = new('lid', D.meshes.new('lid'), w.parent, w); lid.data.materials.append(snow)
    eyes.append(dict(w=w, parts=parts, arc=arc, spiral=spiral, lid=lid, mid=mid, rad=rad, rest=[p.matrix_basis.copy() for p in parts]))
def set_lid(e, cut, tilt):           # веко: часть скорлупы вокруг глаза выше линии cut (−1 — закрыт, 1 — открыт)
    v, f, n, m = [], [], 28, 14; top = 1.0
    for j in range(m + 1):
        for i in range(n + 1):
            x = -1 + 2 * i / n; b = max(-.98, min(.98, cut + tilt * x)); edge = sqrt(max(0, 1 - x * x)); z0 = max(-edge, min(edge, b)); z = z0 + (edge - z0) * j / m
            y = sqrt(max(0, 1 - x * x - z * z)); v.append(e['mid'] + Vector((x * e['rad'].x * 1.07, -y * e['rad'].y * 1.33, z * e['rad'].z * 1.07)))
    for j in range(m):
        for i in range(n): a = j * (n + 1) + i; f.append((a, a + 1, a + n + 2, a + n + 1))
    me = e['lid'].data; me.clear_geometry(); me.from_pydata(v, [], f); me.shade_smooth(); me.update()
smile = named('Wide mischievous smile')[0]; sm = [hm.matrix_world.inverted() @ (smile.matrix_world @ Vector(p.co[:3])) for p in smile.data.splines[0].points]
hl, hh = bounds(hm); hr = (hh - hl) / 2; sm = [(p.x / hr.x, p.z / hr.z) for p in sm]
skin = lambda x, z, k: Vector((x * hr.x * k, -sqrt(max(0, 1 - x * x - z * z)) * hr.y * k, z * hr.z * k))
mouth = [new(n, D.meshes.new(n), hm.parent, hm) for n in ('m1', 'm2', 'm3')]
for o, m in zip(mouth, (dark, tongue, teeth)): o.data.materials.append(m)
named_inner = named('Bright inner smile')
def set_mouth(open_, kind):          # kind: smile — раскрытая улыбка, o — удивлённый круглый рот
    def patch(o, fn, k, n=30, m=10):
        v = [skin(*fn(i / n * 2 - 1, j / m), k) for j in range(m + 1) for i in range(n + 1)]; f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        o.data.clear_geometry(); o.data.from_pydata(v, [], f); o.data.shade_smooth(); o.data.update(); o.hide_render = False
    for o in mouth: o.hide_render = True
    smile.hide_render = kind == 'o'
    for o in named('Smile dimple') + named_inner: o.hide_render = kind == 'o' or (o in named_inner)
    zc = sm[len(sm) // 2][1]; wd = sm[-1][0]
    if kind == 'o': patch(mouth[0], lambda u, v: (u * .2, zc - .16 + (1 - 2 * v) * open_ * .55 * sqrt(max(0, 1 - u * u))), 1.025); return
    if open_ < .03: return
    top = lambda u: zc + (sm[0][1] - zc) * u * u; low = lambda u: top(u) - open_ * sqrt(max(0, 1 - abs(u) ** 2.4))
    W = wd * .93; patch(mouth[0], lambda u, v: (u * W, top(u) + (low(u) - top(u)) * v), 1.022)
    patch(mouth[1], lambda u, v: (u * W * .55, max(low(u * .55) + .012, low(0) + open_ * .42 * sqrt(max(0, 1 - u * u))) * (1 - v) + (low(u * .55) + .012) * v), 1.034)
    patch(mouth[2], lambda u, v: (u * W * .78, top(u * .78) - min(.10, open_ * .28) * v * (1 - .25 * abs(u) ** 3)), 1.036)
ball = D.objects.new('ball', named('Mitten')[0].data.copy()); S.collection.objects.link(ball); ball.data.materials.clear(); ball.data.materials.append(snow); ball.parent = armL
bl, bh = bounds(ball); ball.scale = [.24 / ((bh - bl)[i] / 2) for i in range(3)]
mitt = min(named('Mitten'), key=lambda o: (o.matrix_world.translation - armL.matrix_world.translation).length); ball.location = (armL.matrix_world.inverted() @ mitt.matrix_world.translation) * 1.55 + Vector((0, -.1, 0))
rest = {o: o.location.copy() for o in (head, armL, armR, footL, footR, hat)}
brows = named('Expressive coal eyebrow')

def pose(yaw=.6, lean=0, sy=1, lift=0, nod=0, tilt=0, turn=0, bob=0, L=(.2, 0), R=(.2, 0), fL=(0, 0, 0), fR=(0, 0, 0), lid=1.2, lidt=0, eye='open', wink=False, mouth=.18, kind='smile', flop=0, look=(0, 0), ball_on=False):
    root.matrix_world = Matrix.Translation((0, 0, lift)) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((1 / sqrt(sy), 1 / sqrt(sy), sy, 1))
    head.location = rest[head] + Vector((0, 0, bob)); head.rotation_euler = (nod, tilt, turn)      # nod > 0 — вниз
    for a, (up, sw, *st), s in ((armL, L, 1), (armR, R, -1)):
        a.matrix_basis = Matrix.Translation(rest[a]) @ Matrix.Rotation(-sw, 4, 'X') @ Matrix.Rotation(s * up, 4, 'Y') @ Matrix.Scale(st[0] if st else 1.12, 4)
    for f, (fwd, up, pitch) in ((footL, fL), (footR, fR)): f.location = rest[f] + Vector((0, -fwd, up)); f.rotation_euler = (pitch, 0, 0)
    hat.location = rest[hat] + Vector((0, .03, .05 + abs(flop) * .25)); hat.rotation_euler = (-.16, flop, 0)
    for k, e in enumerate(eyes):
        st = 'closed' if wink and k == 0 else eye
        for p, r in zip(e['parts'], e['rest']): p.hide_render = st != 'open'; p.matrix_basis = Matrix.Translation((look[0], 0, look[1])) @ r
        e['arc'].hide_render = st != 'closed'; e['spiral'].hide_render = st != 'dizzy'; cut = -.98 if st == 'closed' else lid if st == 'open' else 1.2
        e['lid'].hide_render = cut > .97
        if cut <= .97: set_lid(e, cut, lidt * (1 if k == 0 else -1))
    set_mouth(mouth, kind); ball.hide_render = not ball_on

T = 2 * pi; lerp = lambda a, b, t: a + (b - a) * t
def run(t):
    a = t * T; s, c = sin(a), cos(a)
    return dict(yaw=1.0, lean=.17, sy=1 + .07 * cos(2 * a), lift=.16 * abs(s), nod=.04 * cos(2 * a) - .05, tilt=.05 * s, fL=(.34 * s, .26 * max(0, c), .7 * min(0, s)), fR=(-.34 * s, .26 * max(0, -c), -.7 * max(0, s)), L=(.35, -.9 * s, 1.2), R=(.35, .9 * s, 1.2), mouth=.26, flop=.07 * sin(2 * a))
def throw(t):
    i = round(t * 8); k = [.35, .75, 1, 1][min(i, 3)]
    if i < 4: return dict(yaw=.95, lean=-.05 - .2 * k, sy=1 - .05 * k, L=(.4 + 1.35 * k, .6 * k, 1.35), R=(.5, .9 * k, 1.2), fR=(.1, .24 * k, -.3 * k), fL=(-.1, 0, 0), lid=.28, lidt=.35, mouth=.0, ball_on=True, flop=-.05 * k)
    e = [.25, .7, 1, .8][i - 4]
    return dict(yaw=.85 - .15 * e, lean=-.1 + .42 * e, sy=1.04, L=[(1.75, .2, 1.4), (.25, 1.9, 1.4), (.15, 1.5, 1.35), (.2, .7, 1.2)][i - 4], R=(.7, -.8 * e, 1.2), fR=(.28, 0, 0), fL=(-.25, .05 * e, .5 * e), lid=.62, lidt=.3, mouth=.3 * e, ball_on=i == 4, flop=.12 * e)
def hit(t):
    k = math.exp(-3 * t); o = sin(t * T * 1.5)
    return dict(yaw=.55, lean=-.34 * k - .07 * o, sy=1 - .2 * k * cos(t * 11), tilt=-.25 * k - .2 * o * (1 - k), nod=-.15 * k, bob=.12 * k * abs(sin(t * 9)), L=(1.4 + .4 * o, .3, 1.2), R=(1.4 - .4 * o, .3, 1.2), fL=(.1, .18 * k, -.3 * k), eye='closed' if t < .2 else 'dizzy', kind='o', mouth=.36, flop=-.2 * o)
def jump(t):
    return [dict(sy=.74, L=(.2, -.8), R=(.2, -.8), lid=.5, mouth=.05), dict(sy=1.13, lift=.1, L=(1.75, .35, 1.4), R=(1.75, .35, 1.4), fL=(.2, .02, -.4), fR=(-.2, .1, .5), mouth=.4, flop=.12),
            dict(sy=1.05, lift=.1, L=(1.45, .2, 1.3), R=(1.45, .2, 1.3), fL=(-.15, .08, .3), fR=(.15, .02, -.3), mouth=.34, flop=-.16), dict(sy=.7, L=(1.1, .2), R=(1.1, .2), eye='closed', mouth=.12, flop=.05)][round(t * 4)] | dict(yaw=.75)
def laugh(t):
    a = t * T; return dict(yaw=.45, lean=-.08 - .05 * sin(2 * a), sy=1 + .06 * sin(2 * a), nod=-.14 - .08 * sin(2 * a), tilt=.09 * sin(a), L=(-.25, 1.0, 1.15), R=(1.5 + .2 * sin(2 * a), .5, 1.2), fL=(0, .1 * max(0, sin(a)), 0), fR=(0, .1 * max(0, -sin(a)), 0), eye='closed', mouth=.4, flop=.06 * sin(2 * a))
def dance(t):
    a = t * T; s = sin(a); return dict(yaw=.35 + .4 * s, lean=.15 * s, sy=1 + .07 * cos(2 * a), lift=.12 * abs(s), tilt=-.18 * s, L=(1.15 + .6 * s, .3, 1.35), R=(1.15 - .6 * s, .3, 1.35), fL=(.06, .22 * max(0, s), 0), fR=(.06, .22 * max(0, -s), 0), wink=s > .5, mouth=.36, flop=.1 * s)
ANIM = [(run, 10), (throw, 8), (hit, 8), (jump, 4), (laugh, 8), (dance, 10)]
frames = [f(i / n) for f, n in ANIM for i in range(n)]

# кадр ---------------------------------------------------------------------------------------------
cam = S.camera; el = .12; cam.data.type = 'ORTHO'; cam.data.ortho_scale = CELL; c = Vector((0, 0, CELL / 2 - GROUND)); cam.location = c + Vector((0, -10 * cos(el), 10 * sin(el))); cam.rotation_euler = (pi / 2 - el, 0, 0)
r = S.render; r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = SIZE; r.resolution_percentage = 100; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.use_persistent_data = True
S.cycles.device = 'CPU'; S.cycles.samples = 40; S.cycles.use_denoising = True; S.cycles.max_bounces = 5
S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .35
if __name__ == '__main__':
    for i in only if only is not None else range(len(frames)):
        pose(**frames[i]); r.filepath = f'{out}/{who}-{i:02d}.png'; bpy.ops.render.render(write_still=True)
