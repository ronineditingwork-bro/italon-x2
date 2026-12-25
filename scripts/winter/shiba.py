"""Два щенка сиба-ину для новогоднего слоя: python3 -I shiba.py master.blend out/ [a|b] [номера кадров] [размер]  (из master.blend — только свет и камера)
Порядок и число кадров ANIM обязаны совпадать с ANIM в site/js/winter.mjs. Сборка листов — pack.py."""
import sys, math, random
from math import sin, cos, pi, sqrt
import bpy
from mathutils import Matrix, Vector, noise
src, out = sys.argv[1:3]; who = sys.argv[3] if len(sys.argv) > 3 else 'a'
only = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[4] else None
SIZE = int(sys.argv[5]) if len(sys.argv) > 5 else 360
CELL, GROUND = 3.9, 0.3             # сторона кадра в единицах модели и высота «земли» над его низом
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
S = bpy.context.scene; D = bpy.data
for o in list(D.objects):
    if o.type not in ('LIGHT', 'CAMERA'): D.objects.remove(o)
RED = who == 'a'; seed = 3 if RED else 8
COAT, TAN, CREAM = ((.68, .23, .045), (.80, .40, .13), (.93, .82, .66)) if RED else ((.018, .015, .016), (.62, .24, .07), (.90, .78, .62))

def material(name, color, rough=.6, coat=0, attr=False, bump=0):
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    if attr: a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'coat'; t.links.new(a.outputs['Color'], b.inputs['Base Color']); b.inputs['Sheen Weight'].default_value = .25
    if bump: n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump; k = t.nodes.new('ShaderNodeBump'); k.inputs['Strength'].default_value = .6; k.inputs['Distance'].default_value = .02; t.links.new(n.outputs[0], k.inputs['Height']); t.links.new(k.outputs[0], b.inputs['Normal'])
    return m
FUR = material('fur', COAT, .75, attr=True); BLACK = material('nose', (.012, .010, .012), .22, .8); EYE = material('eye', (.020, .008, .004), .06, 1); IRIS = material('iris', (.17, .055, .015), .15, 1); GLINT = material('glint', (1, 1, 1), .1); TONGUE = material('tongue', (.90, .20, .22), .35, .4); MOUTH = material('mouth', (.12, .015, .02), .7); EAR = material('ear', (.88, .52, .44), .8); LASH = material('lash', (.01, .008, .008), .4); LID = LASH if RED else material('lid', (.95, .72, .45), .4);      # на чёрной морде тёмных ресниц не видно
SNOW = material('snow', (.90, .94, 1), .7, bump=9)
g = next(n for n in GLINT.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); g.inputs['Emission Color'].default_value = (1, 1, 1, 1); g.inputs['Emission Strength'].default_value = 2.5

def obj(name, data, parent, loc=(0, 0, 0), scale=(1, 1, 1), mat=None):
    o = D.objects.new(name, data); S.collection.objects.link(o); o.parent = parent; o.location = loc; o.scale = scale
    if mat: data.materials.append(mat)
    return o
empty = lambda name, parent, loc=(0, 0, 0): obj(name, None, parent, loc)
def sphere(n=32):
    v, f, m = [], [], n // 2
    for j in range(m + 1):
        for i in range(n): a, b = 2 * pi * i / n, pi * j / m; v.append((sin(b) * cos(a), sin(b) * sin(a), cos(b)))
    for j in range(m):
        for i in range(n): f.append((j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n))
    return v, f
def ball(name, parent, c, r, mat, rot=None, n=32):
    v, f = sphere(n); me = D.meshes.new(name); me.from_pydata(v, [], f); me.validate(); me.shade_smooth(); o = obj(name, me, parent, c, r if hasattr(r, '__len__') else (r,) * 3, mat)
    if rot: o.rotation_euler = rot
    return o
def tube(name, parent, pts, radii, mat):
    c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 5; c.use_fill_caps = True; s = c.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 3; s.resolution_u = 8
    for p, q, r in zip(s.points, pts, radii): p.co = (*q, 1); p.radius = r
    return obj(name, c, parent, mat=mat)
def pelt(name, parent, blobs, cream, count, length, voxel=.035):
    """Слить шары в одно тело, раскрасить (cream(p): 0 — основной окрас, 1 — светлые места) и вырастить шерсть."""
    v0, f0 = sphere(24); v, f = [], []
    for c, r, *rot in blobs:
        r = r if hasattr(r, '__len__') else (r,) * 3; R = Matrix.Rotation(rot[0], 3, rot[1]) if rot else Matrix.Identity(3); k = len(v)
        v += [tuple(R @ Vector((p[0] * r[0], p[1] * r[1], p[2] * r[2])) + Vector(c)) for p in v0]; f += [tuple(i + k for i in q) for q in f0]
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.validate(); o = obj(name, me, None); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; k = o.modifiers.new('s', 'SMOOTH'); k.factor = .5; k.iterations = 14
    bpy.context.view_layer.update(); me = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o); me.shade_smooth()
    at = me.color_attributes.new('coat', 'BYTE_COLOR', 'CORNER'); col = []
    for q in me.vertices:
        t = cream(q.co); t = max(0, min(1, t + (.10 * noise.noise(q.co * 7) if t > .04 else 0))); a, b, w = (Vector(COAT), Vector(TAN), t / .5) if t < .5 else (Vector(TAN), Vector(CREAM), (t - .5) / .5)
        col.append(a.lerp(b, w))
    for l in me.loops: at.data[l.index].color = (*col[l.vertex_index], 1)
    me.color_attributes.active_color = at; me.color_attributes.render_color_index = 0
    o = obj(name, me, parent, mat=FUR); o.modifiers.new('fur', 'PARTICLE_SYSTEM'); st = o.particle_systems[0].settings; st.type = 'HAIR'; st.count = count; st.hair_length = length; st.use_advanced_hair = True; st.brownian_factor = length * .22; st.child_type = 'SIMPLE'; st.rendered_child_count = 14; st.child_length = 1; st.child_radius = .05; st.roughness_2 = .02; st.root_radius = 1.3; st.tip_radius = .15; st.radius_scale = .006
    st.object_align_factor = (0, length * .9, -length * .35)
    return o
near = lambda p, c, r: max(0, 1 - (p - Vector(c)).length / r)
step = lambda x, a, b: max(0, min(1, (x - a) / (b - a)))

# строение: смотрит в −Y, лапы на z = 0 ------------------------------------------------------------
root = empty('root', None); body = empty('body', root, (0, 0, .92))
pelt('torso', body, [((0, -.42, .06), (.44, .44, .44)), ((0, 0, .02), (.39, .5, .38)), ((0, .42, .03), (.41, .40, .41)), ((0, -.60, .28), (.33, .30, .36))], lambda p: max(step(-p.z, .08, .26), step(-p.y - .45, .10, .34) * step(.52 - p.z, 0, .2)), 5200, .075)
head = empty('head', body, (0, -.66, .56))
C = lambda p: max(step(-p.y, .30, .44) * step(.02 - p.z, -.06, .04), step(-p.z, .10, .24) * step(.2 - p.y, 0, .2), 1.5 * near(p, (.185, -.48, .30), .15), 1.5 * near(p, (-.185, -.48, .30), .15), .95 * step(-p.y, .33, .44) * step(.07 - abs(p.x), -.02, .05) * step(.16 - p.z, 0, .1))
pelt('skull', head, [((0, -.04, .10), (.55, .50, .47)), ((.27, -.14, -.10), (.30, .30, .26)), ((-.27, -.14, -.10), (.30, .30, .26)), ((0, -.46, -.10), (.225, .27, .165)), ((0, -.40, -.17), (.20, .24, .13))], C, 5200, .06, .03)
for s in (-1, 1):                     # уши
    e = empty('ear', head, (s * .33, .03, .43)); e.rotation_euler = (-.12, s * .20, s * -.25)
    pelt('earfur', e, [((0, 0, .02), (.20, .10, .14)), ((0, 0, .15), (.155, .08, .13)), ((0, .0, .27), (.105, .06, .11)), ((0, .0, .37), (.055, .04, .07))], lambda p: 0, 700, .04, .022)
    ball('earin', e, (0, -.080, .13), (.105, .03, .17), EAR)
    ey = empty('eye', head, (s * .215, -.478, .125)); ey.rotation_euler = (0, 0, s * .30)
    ey['side'] = s; ball('open', ey, (0, 0, 0), (.088, .055, .105), EYE, (0, s * -.25, 0)); ball('open', ey, (0, -.022, -.012), (.066, .038, .078), IRIS); ball('open', ey, (0, -.036, 0), (.046, .028, .056), EYE); ball('open', ey, (-.026, -.062, .038), (.025, .010, .027), GLINT); ball('open', ey, (.026, -.058, -.036), (.012, .008, .012), GLINT)
    tube('closed', ey, [(-.10, .0, -.035), (-.06, -.045, .030), (0, -.06, .055), (.06, -.045, .030), (.10, .0, -.035)], [.012, .019, .021, .019, .012], LID)
    tube('dizzy', ey, [(.10 * t / 40 * cos(t / 40 * 4.5 * pi), -.07, .10 * t / 40 * sin(t / 40 * 4.5 * pi)) for t in range(41)], [.011] * 41, LID)
ball('nose', head, (0, -.745, -.030), (.080, .055, .060), BLACK)
jaw = empty('jaw', head, (0, -.36, -.22)); pelt('jawfur', jaw, [((0, -.12, -.02), (.165, .22, .065)), ((0, -.02, .0), (.17, .14, .08))], lambda p: 1, 700, .035, .022)
ball('inner', jaw, (0, -.13, .035), (.14, .19, .035), MOUTH); tongue = ball('tongue', jaw, (0, -.235, .055), (.092, .20, .026), TONGUE, (.28, 0, 0))
for s in (-1, 1): tube('smile', head, [(0, -.735, -.115), (s * .05, -.735, -.175), (s * .13, -.68, -.185), (s * .195, -.565, -.135), (s * .225, -.50, -.075)], [.008, .012, .012, .011, .006], LASH)
tail = empty('tail', body, (0, .74, .26)); ts = [(-.6 + 5.2 * i / 11) for i in range(12)]
pelt('tailfur', tail, [((.03 * i / 11, .02 - .27 * sin(t) * (1 - i * .035) + .10, .20 - .27 * cos(t) * (1 - i * .035)), .165 - .006 * i) for i, t in enumerate(ts)], lambda p: step(.17 - (Vector((p.y - .10, p.z - .20))).length, 0, .10), 1700, .10, .03)
legs = {}
for n, x, y in (('FL', -.23, -.46), ('FR', .23, -.46), ('BL', -.24, .46), ('BR', .24, .46)):
    front = n[0] == 'F'; h = empty(n, body, (x, y, -.10)); k = empty(n + 'k', h, (0, 0, -.36))
    pelt(n + 'u', h, [((0, 0, -.02), (.175, .20 if front else .27, .24)), ((0, 0, -.22), (.14, .15, .20))], lambda p: .9 * step(-p.z, .16, .34), 900, .055, .03)
    pelt(n + 'l', k, [((0, 0, 0), (.125, .13, .14)), ((0, 0, -.18), (.115, .118, .18)), ((0, -.055, -.36), (.145, .19, .10))], lambda p: .72 + .4 * step(-p.z, .10, .3), 1100, .045, .026)
    legs[n] = (h, k)
# шарф
wool = [material('wool', c, .9, bump=60) for c in ((((.012, .20, .30)) if RED else (.60, .012, .03)), (.90, .87, .80))]; nk = empty('scarf', body, (0, -.62, .27)); nk.rotation_euler = (.75, 0, 0)
for j in range(22): a0, a1 = 2 * pi * j / 22, 2 * pi * (j + 1.05) / 22; tube('wrap', nk, [(.47 * cos(a0 + (a1 - a0) * i / 3), .47 * sin(a0 + (a1 - a0) * i / 3), 0) for i in range(4)], [.105] * 4, wool[j % 2])
ends = empty('ends', body, (-.44, -.38, .36))
for j in range(8): b = ball('end', ends, (-.05 - .012 * j, .03 + .075 * j, -.02 - .035 * j), (.045, .052, .105), wool[j % 2])
bal = ball('snowball', root, (0, 0, 0), .19, SNOW)
cap = empty('cap', head, (0, -.10, .54)); [ball('cap', cap, c, r, SNOW) for c, r in (((0, 0, .02), (.30, .27, .13)), ((-.17, -.10, -.02), (.15, .15, .09)), ((.16, .05, -.01), (.16, .16, .10)), ((.02, -.02, .13), (.15, .14, .09)))]

deg = math.radians
def pose(yaw=1.15, air=0, pitch=0, roll=0, sy=1, hd=(0, 0, 0), FL=(0, 0), FR=(0, 0), BL=(0, 0), BR=(0, 0), wag=0, curl=0, mouth=.5, eye='open', ear=0, ends_=0, snow=False, cap_=False):
    """Углы лап: (бедро, колено) в градусах, + вперёд; pitch > 0 — нос вниз; hd = (кивок, наклон, поворот); air — высота над землёй."""
    root.matrix_world = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((1 / sqrt(sy), 1 / sqrt(sy), sy, 1)); body.location = (0, 0, 0); body.rotation_euler = (pitch, roll, 0); head.rotation_euler = hd
    for n, (a, b) in dict(FL=FL, FR=FR, BL=BL, BR=BR).items(): h, k = legs[n]; h.rotation_euler = (-deg(a), 0, 0); k.rotation_euler = (-deg(b), 0, 0)
    up = max(0, hd[0]); nk.location = (0, -.62 + .20 * up, .27 - .16 * up); nk.rotation_euler = (.75 + .35 * up, 0, 0)      # голова задрана — шарф сползает к груди
    tail.rotation_euler = (curl - .75 * min(0, pitch), 0, wag); jaw.rotation_euler = (mouth * .75, 0, 0); tongue.hide_render = mouth < .3; ends.rotation_euler = (ends_, 0, 0)
    for o in D.objects:
        if o.name.startswith('ear') and o.type == 'EMPTY': s = 1 if o.location.x > 0 else -1; o.rotation_euler = (-.12 + ear, s * (.20 + abs(ear) * .3), s * -.25)
        if o.parent and o.parent.name.startswith('eye'): o.hide_render = not o.name.startswith(eye)
        if o.parent is cap: o.hide_render = not cap_
    bpy.context.view_layer.update()      # поставить на землю: ниже всех — лапа или зад
    paws = {n: k.matrix_world @ Vector((0, -.06, -.36)) for n, (h, k) in legs.items()}
    low = min(min(q.z for q in paws.values()) - .13, (body.matrix_world @ Vector((0, .46, 0))).z - .42 * sy)
    body.location = (0, 0, (air - low) / sy); bal.hide_render = not snow
    if snow: q = root.matrix_world.inverted() @ ((paws['FL'] + paws['FR']) / 2); bal.location = q + body.location + Vector((0, -.10, .20))

T = 2 * pi; lerp = lambda a, b, t: a + (b - a) * t
def run(t):                          # галоп: сжался — вытянулся
    a = t * T; s, c = sin(a), cos(a)
    return dict(yaw=1.2, air=.13 * max(0, -c), pitch=.13 * s, FL=(62 * -c + 8, -30 * max(0, s) - 8), FR=(62 * -cos(a - .5) + 8, -30 * max(0, sin(a - .5)) - 8), BL=(56 * c - 6, 34 * max(0, s)), BR=(56 * cos(a - .4) - 6, 34 * max(0, sin(a - .4))), hd=(-.10 * s, 0, -.25), wag=.15 * s, curl=-.12 * c, ear=.22 + .12 * c, ends_=.35 + .25 * s, mouth=.75)
def rear(k, fl, fr, **kw):           # на задних лапах; k — насколько встал
    return dict(yaw=1.05, pitch=-1.12 * k, BL=(-38 * k, -26 * k), BR=(-24 * k, -34 * k), FL=fl, FR=fr, hd=(.92 * k, 0, -.25)) | kw
def throw(t):                        # встал на задние, снежок над головой — и швырнул передними лапами
    return [rear(.45, (50, 0), (50, 0), snow=True, mouth=.2), rear(.8, (54, 4), (54, 4), snow=True, mouth=.2), rear(1.04, (52, 8), (52, 8), snow=True, mouth=.2, ear=.1), rear(1.1, (48, 10), (48, 10), snow=True, mouth=.2, ear=.15, sy=.95),
            rear(.95, (72, 6), (72, 6), snow=True, mouth=.6, ear=-.05, sy=1.03), rear(.78, (62, 0), (62, 0), mouth=.85, sy=1.05, ends_=.4), rear(.6, (40, 0), (40, 0), mouth=.85, ends_=.2), rear(.3, (18, 0), (18, 0), mouth=.8)][round(t * 8)]
SIT = dict(yaw=.8, pitch=-.62, BL=(78, -82), BR=(78, -82), FL=(-34, 0), FR=(-34, 0))
def hit(t):                          # снежок в лоб: шлёпнулся, на голове сугроб, глаза-спирали
    k = math.exp(-3 * t); o = sin(t * T * 1.5); return SIT | dict(pitch=-.62 - .35 * k, sy=1 - .16 * k * cos(t * 11), hd=(.48 - .45 * k, .26 * o * (1 - k) + .2 * k, -.35 + .12 * o), FL=(-34 + 60 * k, 0), FR=(-34 + 40 * k, 0), eye='closed' if t < .2 else 'dizzy', mouth=.75, ear=.35 * k + .12, cap_=True, wag=.1 * o)
def jump(t):
    return [dict(sy=.84, pitch=.10, FL=(34, -58), FR=(34, -58), BL=(-30, 60), BR=(-30, 60), hd=(-.1, 0, -.2), mouth=.3), dict(pitch=-.45, sy=1.05, FL=(78, -30), FR=(60, -20), BL=(-42, 4), BR=(-52, 4), hd=(.25, 0, -.25), mouth=.9, ear=.28, ends_=-.3, curl=.2),
            dict(pitch=.22, FL=(48, 6), FR=(38, 6), BL=(-20, 34), BR=(-32, 34), hd=(-.25, 0, -.25), mouth=.9, ear=-.12, ends_=.9, curl=-.2), dict(sy=.82, pitch=.32, FL=(56, 0), FR=(50, 0), BL=(-22, 40), BR=(-22, 40), hd=(-.4, .1, -.25), eye='closed', mouth=.8)][round(t * 4)] | dict(yaw=1.1)
def laugh(t):
    a = t * T; return SIT | dict(yaw=.65, sy=1 + .035 * sin(2 * a), hd=(.40 + .10 * sin(2 * a), .16 * sin(a), -.22), eye='closed', mouth=.85 + .15 * sin(2 * a), wag=.5 * sin(2 * a), ear=.08 * sin(2 * a), FL=(-34 + 46 * max(0, sin(a)), 0))
def dance(t):                        # скачет на задних и машет передними
    a = t * T; s = sin(a); return rear(1.12, (24 + 26 * s, 6), (24 - 26 * s, 6), yaw=.55 + .35 * s, roll=.12 * s, air=.16 * abs(s), sy=1 + .05 * cos(2 * a), mouth=.85, wag=.45 * sin(2 * a), ear=.12 * cos(2 * a), eye='closed' if s > .7 else 'open') | dict(BL=(-48 + 14 * s, -20), BR=(-48 - 14 * s, -20), hd=(1.0, -.18 * s, -.1))
frames = [f(i / n) for f, n in ((run, 10), (throw, 8), (hit, 8), (jump, 4), (laugh, 8), (dance, 10)) for i in range(n)]

cam = S.camera; el = .12; cam.data.type = 'ORTHO'; cam.data.ortho_scale = CELL; c = Vector((0, 0, CELL / 2 - GROUND)); cam.location = c + Vector((0, -10 * cos(el), 10 * sin(el))); cam.rotation_euler = (pi / 2 - el, 0, 0)
r = S.render; r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = SIZE; r.resolution_percentage = 100; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.use_persistent_data = True
S.cycles.device = 'CPU'; S.cycles.samples = 40; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.view_settings.exposure = .45
for i in only if only is not None else range(len(frames)):
    pose(**frames[i]); r.filepath = f'{out}/{who}-{i:02d}.png'; bpy.ops.render.render(write_still=True)
