"""Объёмные цифры года под снегом для новогодней полосы: python3 -I year.py master.blend 2027 font.ttf out.png (шапка — от Пухлика)."""
import sys, re, random
from math import pi, sin, cos
import bpy
from mathutils import Matrix, Vector
src, year, font, out = sys.argv[1:5]
bpy.ops.wm.open_mainfile(filepath=src, use_scripts=False)
S = bpy.context.scene; D = bpy.data; random.seed(7)
snow = D.objects['Big round head'].data.materials[0]
HAT = ('Soft rib-knit crown', 'Thick folded knit cuff', 'Cuff knit rib', 'V-shaped knit stitch', 'Pompom')
hats = [(o, o.matrix_world.copy()) for o in D.objects if o.name.startswith(HAT)]; mid = D.objects['Thick folded knit cuff'].matrix_world.translation.copy()
for o, m in hats: o.parent = None; o.matrix_world = m
for o in list(D.objects):
    if o.type not in ('LIGHT', 'CAMERA') and o not in [h for h, _ in hats]: D.objects.remove(o)
def material(name, color, rough):
    m = D.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = .6; return m
colors = [material('red', (.72, .02, .035), .25), material('teal', (.01, .34, .33), .3)]
f = D.fonts.load(font); x = 0; digits = []
for i, ch in enumerate(year):
    c = D.curves.new('d', 'FONT'); c.body = ch; c.font = f; c.size = 2.6; c.extrude = .22; c.bevel_depth = .09; c.bevel_resolution = 5; c.offset = .02; c.materials.append(colors[i % 2])
    o = D.objects.new('d', c); S.collection.objects.link(o); o.rotation_euler = (pi / 2, 0, 0); bpy.context.view_layer.update()
    w = o.dimensions.x; bb = [v[0] for v in o.bound_box]; o.location = (x - min(bb), 0, 0); x += w + .12; digits.append(o)
for i, o in enumerate(digits): o.location.x -= x / 2; o.rotation_euler = (pi / 2, (-.05, .04, -.03, .06)[i % 4], 0); o.location.z = (0, .06, 0, .04)[i % 4]
for o, m in hats: o.matrix_world = Matrix.Translation((0, 0, -50)) @ m      # чтобы снег ложился на цифры, а не на шапку
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
balls = D.metaballs.new('cap'); balls.resolution = balls.render_resolution = .035; balls.threshold = .3; cap = D.objects.new('cap', balls); S.collection.objects.link(cap); balls.materials.append(snow)
top = 2.2; gx = -x / 2
while gx < x / 2:                    # снег ложится туда, куда падает сверху
    for gy in (-.2, -.07, .07, .2):
        ok, p, n, *_ = S.ray_cast(dg, Vector((gx, gy, 6)), Vector((0, 0, -1)))
        if ok and n.z > .35:
            e = balls.elements.new(); e.co = p + Vector((0, 0, .03)); e.radius = random.uniform(.19, .27)
            if gy == -.2 and random.random() < .22:
                for k in range(1, random.randint(2, 5)): e = balls.elements.new(); e.co = p + Vector((0, -.12, -.07 * k)); e.radius = .15 - .012 * k
    gx += .07
o0 = digits[-1]; bb = [o0.matrix_world @ Vector(v) for v in o0.bound_box]; hx = (min(v.x for v in bb) + max(v.x for v in bb)) / 2 + .1; hz = max(v.z for v in bb)
M = Matrix.Translation((hx, 0, hz - .02)) @ Matrix.Rotation(.24, 4, 'Y') @ Matrix.Scale(.72, 4) @ Matrix.Translation(-mid)
for o, m in hats: o.matrix_world = M @ m
cam = S.camera; W, H = x + .7, 3.2; cam.data.type = 'ORTHO'; cam.data.ortho_scale = W; el = .16; c = Vector((.08, 0, H / 2 - .34)); cam.location = c + Vector((0, -10 * cos(el), 10 * sin(el))); cam.rotation_euler = (pi / 2 - el, 0, 0)
r = S.render; r.engine = 'CYCLES'; r.resolution_x = 560; r.resolution_y = round(560 * H / W); r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
S.cycles.device = 'CPU'; S.cycles.samples = 64; S.cycles.use_denoising = True; S.view_settings.exposure = .55; r.filepath = out; bpy.ops.render.render(write_still=True)
from PIL import Image
m = Image.open(out); m.crop(m.getbbox()).save(re.sub(r'\.png$', '.webp', out), quality=86, method=6)      # для сайта: public/media/winter/<год>.webp
