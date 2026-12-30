"""Finished pictures for the page, rendered with Cycles from the same models:
train, crew with real strands of fur, buildings, rocks and plants.

  KIT=/tmp/kit KIT_ONLY=1 python train.py   (and props, nature, crew --still)
  KIT=/tmp/kit python stills.py [names...]  -> tools/blender/out/*.png
Set DRAFT=1 for quick looks.
"""
import os, sys, math, random
import bpy
from mathutils import Vector
sys.argv.append('--still')
from lib import Model, srgb, mix, tint, make_mat
import crew, train
from crew import assemble

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)
KIT = os.environ['KIT']; DRAFT = bool(os.environ.get('DRAFT'))
F = -math.pi / 2  # characters look along +X, the camera stands at -Y
HAIR = 7000 if DRAFT else 26000


def open_kit():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in ('built', 'nature', 'train', 'crew'):
        have = {o.name for o in bpy.data.objects}
        with bpy.data.libraries.load(f'{KIT}/{f}.blend') as (a, b): b.objects = [n for n in a.objects]
        for o in b.objects:
            if o is None: continue
            o.hide_render = True
            root = o.parent or o
            if f == 'nature' and root.name[-4:-3] == '.' and o.type == 'EMPTY':  # newer plants win over the early ones
                n = root.name[:-4]; bpy.data.objects[n].name = n + '_old'; root.name = n
    bpy.context.scene.collection  # parts stay unlinked until put() copies them


def put(name, at=(0, 0, 0), yaw=0, s=1., rot=None):
    e = bpy.data.objects.new(name + '_i', None); bpy.context.scene.collection.objects.link(e)
    e.location = at; e.rotation_euler = rot or (0, 0, yaw); e.scale = (s,) * 3 if isinstance(s, (int, float)) else s
    for c in bpy.data.objects[name].children:
        o = c.copy(); o.parent = e; o.hide_render = False; bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); return e


def ob(m, at=(0, 0, 0), yaw=0, s=1.):
    r = m.build(ao=False); r.location = at; r.rotation_euler = (0, 0, yaw); r.scale = (s,) * 3
    for c in r.children: c.hide_render = False
    return r


def ground(col, col2=None, size=160, bump=.35, z=0):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=size, location=(0, 0, z)); g = bpy.context.object
    from mathutils import noise
    for v in g.data.vertices:
        d = max(0, math.hypot(v.co.x, v.co.y) - 7) / 30
        v.co.z = noise.noise(v.co * .11) * min(2.4, d * 2.2) + noise.noise(v.co * .9) * .03
    for p in g.data.polygons: p.use_smooth = True
    m = bpy.data.materials.new('ground'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .92
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .5; n.inputs['Detail'].default_value = 8
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = (*srgb(col), 1); r.color_ramp.elements[1].color = (*srgb(col2 or col), 1)
    nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 7; n2.inputs['Detail'].default_value = 9; nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .12; nt.links.new(n2.outputs[0], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
    g.data.materials.append(m); return g


def rails(x0, x1, y=0, z=0, ends=False):
    x = x0 + .4
    while x < x1: put('sleeper', (x, y, z)); x += .78
    m = Model('rails')
    for q in (-.86, .86):
        L = x1 - x0; c = (x0 + x1) / 2
        m.box((L, .09, .16), '#6d6fae', (c, y + q, z + .27), cls='metal', bevel=.02); m.box((L, .24, .05), '#5a5c98', (c, y + q, z + .17), cls='metal', bevel=.01); m.box((L, .13, .06), '#a9acd8', (c, y + q, z + .36), cls='metal', bevel=.02)
    return ob(m)


def sky(top, low, power=1.):
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (*srgb(low), 1); r.color_ramp.elements[1].color = (*srgb(top), 1); r.color_ramp.elements[0].position = .02; r.color_ramp.elements[1].position = .45
    nt.links.new(tc.outputs['Generated'], s.inputs[0]); nt.links.new(s.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = power


def sun(rot, energy=4, col=(1, .87, .68), soft=.06):
    L = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); L.data.energy = energy; L.data.angle = soft; L.data.color = col; L.rotation_euler = [math.radians(a) for a in rot]; bpy.context.scene.collection.objects.link(L)


def area(at, to, power, size=2., col=(1, 1, 1)):
    L = bpy.data.objects.new('area', bpy.data.lights.new('area', 'AREA')); L.data.energy = power; L.data.size = size; L.data.color = col; L.location = at; L.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(L); L.visible_camera = False


def point(at, power, col=(1, .6, .25), r=.1):
    L = bpy.data.objects.new('pt', bpy.data.lights.new('pt', 'POINT')); L.data.energy = power; L.data.color = col; L.data.shadow_soft_size = r; L.location = at; bpy.context.scene.collection.objects.link(L)


def puff(at, r, n=9, col='#fff4e4', seed=1, glow=0):
    rnd = random.Random(seed); m = Model('puff')
    for i in range(n * 3):
        d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized() * r * (rnd.uniform(.0, .5) if i < n else rnd.uniform(.55, .95))
        m.ball(r * (rnd.uniform(.4, .6) if i < n else rnd.uniform(.16, .34)), col, [a + q for a, q in zip(at, d)], cls='cloth' if not glow else 'glow', seg=20)
    e = ob(m); o = e.children[0]; q = o.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = r * .045; q.use_smooth_shade = True
    q = o.modifiers.new('s', 'SMOOTH'); q.iterations = 5
    for sc_, k in ((.42, .16), (.16, .07)):
        t = bpy.data.textures.new('c', 'CLOUDS'); t.noise_scale = r * sc_; t.noise_depth = 3; q = o.modifiers.new('d', 'DISPLACE'); q.texture = t; q.strength = r * k * 1.6; q.texture_coords = 'GLOBAL'
    mt = bpy.data.materials.new('smoke'); mt.use_nodes = True; b = mt.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = 1; b.inputs['Subsurface Weight'].default_value = .6; b.inputs['Subsurface Radius'].default_value = (r * .5,) * 3
    if glow: b.inputs['Emission Color'].default_value = (*srgb(col), 1); b.inputs['Emission Strength'].default_value = 5
    o.data.materials.clear(); o.data.materials.append(mt)
    return e


def shoot(name, cam, to, size=(960, 720), lens=50, focus=None, fstop=2.8, samples=None, clear=False, ortho=None, look='AgX - Medium High Contrast', exposure=.25):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24 if DRAFT else (samples or 60); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24; sc.cycles.sample_clamp_indirect = 4
    k = .5 if DRAFT else 1; sc.render.resolution_x, sc.render.resolution_y = int(size[0] * k), int(size[1] * k); sc.render.film_transparent = clear
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); c.location = cam; c.rotation_euler = (Vector(to) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(c); sc.camera = c; c.data.lens = lens
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    elif focus: c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(focus) - Vector(cam)).length; c.data.dof.aperture_fstop = fstop
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = look; sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA' if clear else 'RGB'; sc.render.filepath = f'{OUT}/{name}.png'
    bpy.ops.render.render(write_still=True); print('done', name, flush=True)


def scatter(names, n, box, seed=1, s=(.8, 1.3), avoid=lambda x, y: False):
    r = random.Random(seed); k = 0
    while k < n:
        x, y = r.uniform(box[0], box[1]), r.uniform(box[2], box[3]); k += 1
        if not avoid(x, y): put(r.choice(names), (x, y, 0), r.uniform(0, 6), r.uniform(*s))


def train_car(name, x, y=0, wheels=()):
    put(name, (x, y, .4 - .4))
    for w in wheels:
        for q in (-.86, .86): put('wheelSmall', (x + w, y + q, .48))


def loco(x, y=0):
    put('loco', (x, y, 0))
    for q in (-.86, .86):
        for w in (-1.45, -.02): put('wheelBig', (x + w, y + q, .74))
        for w in (1.3, 2.35): put('wheelSmall', (x + w, y + q * .8, .46))
    put('rod', (x - .735, y - 1.02, .74))


def desert():
    sky('#3f86d8', '#ffd9a0', .9); sun((48, 18, -28), 4.6); ground('#d9783e', '#f0a45c')
    put('rangeSandA', (-10, 46, -1), 0, 1.1); put('rangeSandB', (22, 40, -1), .2, 1.1); put('cliffSand', (12, 19, 0), .3, 1.1); put('spireSand', (-13, 21, 0), 0, 1.1)


# ---- the pictures -----------------------------------------------------------
def protect():
    desert(); rails(-14, 14); train_car('gunwagon', 0, 0, (-1.1, 1.1)); put('carriage', (.35, 0, 1.17)); put('cannon', (.35, 0, 1.85), rot=(0, -.16, 0))
    assemble('rabbit', (-1.05, -.05, 2.60), F + .95, 1.05, look=(0, -.04, -.15), L=(150, 14, 10, 30), R=(34, 40, -20, 60), open_=1.05, squint=.9, hair=HAIR)
    puff((2.9, 0, 2.35), .62, 14, '#ffe9cc', 3); puff((3.7, .1, 2.6), .5, 10, '#ffd9ae', 5); puff((2.15, 0, 2.2), .28, 7, '#ffb347', 6, 1); m = Model('shot'); m.ball(.27, '#2a2036', (4.55, -.05, 2.72), cls='iron', seg=40); ob(m); point((2.2, -.5, 2.3), 160)
    scatter(['grassDry', 'pebblesSand', 'rockASand'], 60, (-9, 12, 2.4, 13), 4); put('cactusA', (-4.4, 6.5, 0), .4)
    shoot('protect', (4.3, -7.2, 3.3), (1.2, 0, 2.2), lens=46, focus=(-1, -.2, 2.6), fstop=1.6)


def craft():
    sky('#79b8c8', '#e9ffd0', .8); sun((44, 24, 40), 4.4, (1, .92, .72)); ground('#4f8a35', '#86b04a')
    for i, (x, y, s) in enumerate([(-5, 5, 1.1), (-2.2, 7.5, 1.2), (1.4, 7, 1.1), (4.6, 5.4, 1.15), (8, 8, 1.3), (-8.6, 8, 1.3)]): put('tree' if i % 2 else 'tree2', (x, y, 0), i * 1.3, s)
    put('cliffMoss', (0, 17, 0), 0, 1.4); put('cliffMoss', (-11, 15, 0), 2, 1.3)
    m = Model('bench')
    for i in range(4): m.plank((3.0, .34, .13), ['#c98a4a', '#b97a3e', '#d29a58', '#c0803f'][i], (0, -.52 + i * .35, 1.05))
    for x in (-1.25, 1.25):
        for y in (-.42, .42): m.plank((.2, .2, 1.05), '#8a5a30', (x, y, .5))
    m.plank((2.6, .12, .16), '#8a5a30', (0, -.42, .42)); ob(m)
    # anvil with a glowing bar
    a = Model('anvil'); a.box((.34, .3, .16), '#4d4a63', (0, 0, .08), cls='iron', bevel=.03); a.box((.2, .2, .18), '#4d4a63', (0, 0, .22), cls='iron', bevel=.03); a.box((.62, .27, .17), '#6a6786', (0, 0, .38), cls='iron', bevel=.03); a.cyl(.13, .34, '#6a6786', (-.44, 0, .39), (0, -math.pi / 2, 0), cls='iron', r2=.02); a.box((.42, .07, .06), '#ff8a2a', (.12, -.02, .5), cls='glow', bevel=.01); ob(a, (.28, -.12, 1.12), .15)
    # a small rail laid ready, lumps of coal and ore, a mug of nails
    b = Model('bits'); random.seed(4)
    for i in range(7): b.rock((.15,.14,.13), '#3a3148', '#5a5070', (-1.12 + random.uniform(-.2, .2), -.2 + random.uniform(-.2, .25), 1.17 + (i > 4) * .13), (i, i * 2, 0), n=16)
    for i in range(5): b.rock((.14,.13,.12), '#d99a24', '#ffd75a', (1.15 + random.uniform(-.17, .17), -.25 + random.uniform(-.15, .2), 1.17 + (i > 3) * .12), (i, i, 0), n=16, cls='metal')
    ob(b)
    # hammer mid swing
    h = Model('hammer'); h.cyl(.035, .72, '#b97a3e', (0, 0, .1), cls='wood'); h.box((.36, .16, .16), '#8d8aa8', (0, 0, .46), cls='iron', bevel=.03); r = ob(h, (-.42, -.42, 1.2)); r.rotation_euler = (math.pi / 2 - .1, 0, -1.0)
    assemble('beaver', (-.1, .82, 1.56), F, 1.08, look=(0, .16, .05), L=(24, 52, -20, 60), R=(30, 46, 0, 70), open_=.95, squint=.9, lamp=False, hair=HAIR)
    lg = Model('logs')
    for i, (x, z) in enumerate([(-.42, .24), (.06, .24), (.54, .24), (-.18, .62), (.3, .62)]): lg.cyl(.235, 1.7, '#9a6a3c', (x, 0, z), (math.pi / 2, 0, 0), cls='wood'); lg.cyl(.2, .02, '#f0cd92', (x, -.86, z), (math.pi / 2, 0, 0), cls='wood'); lg.torus(.12, .008, '#c08a4c', (x, -.875, z), (math.pi / 2, 0, 0), cls='wood')
    ob(lg, (-2.5, .1, 0), .25); put('stump', (2.4, -.1, 0)); p = Model('pick'); p.cyl(.045, 1.25, '#b97a3e', (0, 0, .5), cls='wood'); p.tube([(-.5, 0, .95), (-.25, 0, 1.1), (0, 0, 1.13), (.25, 0, 1.1), (.5, 0, .95)], .06, '#a9acc8', 'iron'); r = ob(p, (2.4, -.1, .42)); r.rotation_euler = (.1, .35, .5)
    scatter(['grass', 'flowers', 'fern', 'grassLow'], 240, (-7, 7, .4, 7), 6, (.8, 1.3), lambda x, y: abs(x) < 1.8 and y < 1.3); point((.4, -.5, 1.9), 30)
    shoot('craft', (1.2, -5.8, 2.7), (.0, 0, 1.45), lens=46, focus=(-.1, .4, 1.8), fstop=1.8)


def watch(at, s, rot):
    m = Model('watch'); X = (math.pi / 2, 0, 0)
    m.cyl(1., .24, '#e0a02c', (0, 0, 0), X, cls='metal', bevel=.06, seg=64); m.torus(.94, .085, '#ffcf5a', (0, -.14, 0), X, seg=64, sub=14); m.cyl(.86, .02, '#fff6df', (0, -.135, 0), X, cls='matte', seg=64)
    for i in range(12):
        a = i * math.pi / 6; q = i % 3 == 0; m.box((.06 if q else .035, .02, .17 if q else .1), '#2d1033', (math.sin(a) * .69, -.155, math.cos(a) * .69), (0, a, 0), cls='matte', bevel=.004)
    for a, L, w, c in ((-.42, .56, .055, '#2d1033'), (.95, .4, .075, '#2d1033'), (2.6, .6, .022, '#d3302c')): m.box((w, .02, L), c, (math.sin(a) * L * .42, -.185, math.cos(a) * L * .42), (0, a, 0), cls='paint', bevel=.006)
    m.ball(.07, '#ffcf5a', (0, -.2, 0), cls='metal'); m.cyl(.11, .22, '#e0a02c', (0, 0, 1.12), cls='metal', seg=24); m.ball(.15, '#ffcf5a', (0, 0, 1.28), s=(1, 1, .75), cls='metal'); m.torus(.19, .035, '#ffcf5a', (0, 0, 1.44), X)
    for i in range(16): t = i / 15; m.torus(.085, .022, '#f0b840', (t * 1.9, .05 + math.sin(t * 5) * .06, 1.6 + t * .8 - math.sin(t * 3.1) * .35), (i % 2 * 1.57, .3, 0), seg=16, sub=8, s=(1.35, 1, 1))
    r = ob(m, at, 0, s); r.rotation_euler = rot; return r


def deliver():
    sky('#4a7fd0', '#ffe2b4', .9); sun((52, 10, -46), 4.8); ground('#c98452', '#e6ab6c'); rails(-26, 22); loco(1.4); train_car('tender', -3.3, 0, (-.9, .9)); train_car('cargo', -7.4, 0, (-1.1, 1.1))
    put('station', (3.6, 4.4, 0), 0); put('houseB', (-6.5, 9, 0)); put('houseC', (-12.5, 9.4, 0)); put('rangeSandA', (6, 44, -1), 0, 1.1); put('waterTower', (11.5, 7, 0))
    from train import crate, barrel, WOODL
    m = Model('goods'); crate(m, 1.0, (-2.1, -3.6, 0), .2); crate(m, .8, (-1.05, -3.9, 0), -.25, '#d89a55'); crate(m, .72, (-1.9, -3.6, 1.0), -.3, '#c98a4a'); barrel(m, (-3.1, -3.5, 0), .4, 1.0); ob(m)
    assemble('raccoon', (-1.05, -4.04, 1.70), F + .12, 1.0, sit=True, look=(0, 0, .12), L=(100, 12, 88, 72), R=(16, 40, 0, 44), squint=.9, hair=HAIR)
    puff((3.95, 0, 5.2), .8, 14, '#fff6ea', 3); puff((3.1, .1, 6.2), 1.0, 14, '#fff6ea', 8); puff((3.4, -1.5, .7), .42, 9, '#fff6ea', 4)
    watch((1.0, -5.0, 1.28), .62, (-.08, .14, .12))
    scatter(['grassDry', 'pebblesSand'], 50, (-10, 10, -3.4, -1.9), 4)
    shoot('deliver', (.5, -10.4, 2.7), (-.05, 0, 1.75), lens=52, focus=(-.6, -4.6, 1.5), fstop=2.2)


def medals():
    sky('#ffd0a0', '#ff9f6a', .55)
    m = Model('wall')
    for i in range(9): m.plank((7.5, .2, .62), ['#8a2f4e', '#7d2846', '#943654'][i % 3], (0, .4, -2.4 + i * .64), bevel=.03)
    ob(m)
    def star(m, r, c, y):
        import bmesh
        v = [(math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * .45), math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * .45)) for i in range(10)]
        V = [(x, y, z) for x, z in v] + [(x, y + .06, z) for x, z in v] + [(0, y - .13, 0)]; f = [(i, (i + 1) % 10, 20) for i in range(10)] + [(i, i + 10, (i + 1) % 10 + 10, (i + 1) % 10) for i in range(10)]
        b = bmesh.new(); vs = [b.verts.new(p) for p in V]; [b.faces.new([vs[j] for j in q]) for q in f]; b.normal_update(); m.add(b, 'metal', c)
    for x, z, s, c, c2, rb in ((-1.62, -.42, .82, '#c9713a', '#f0a070', '#0f9c98'), (1.62, -.42, .82, '#a9b4d2', '#eef2ff', '#0f9c98'), (0, -.12, 1.14, '#e09a1c', '#ffd24a', '#d3302c')):
        w = Model('medal'); X = (math.pi / 2, 0, 0)
        w.cyl(.92, .16, c, (0, 0, 0), X, cls='metal', bevel=.05, seg=72); w.torus(.84, .07, c2, (0, -.1, 0), X, seg=72, sub=14)
        for i in range(28): a = i * math.tau / 28; w.ball(.034, c2, (math.sin(a) * .70, -.1, math.cos(a) * .70), cls='metal', seg=12)
        star(w, .5, c2, -.11); w.torus(.15, .035, c2, (0, -.02, 1.0), X)
        for q in (-1, 1):
            w.box((.44, .05, 2.6), rb, (q * .36, .06 + q * .03, 2.2), (0, q * .26, 0), cls='cloth', bevel=.015); w.box((.12, .056, 2.6), '#ffe9b8', (q * .36, .055 + q * .03, 2.2), (0, q * .26, 0), cls='cloth', bevel=.01)
        r = ob(w, (x, -.12 if s > 1 else 0, z), 0, s); r.rotation_euler = (-.05, 0, {0: 0}.get(x, -.12 if x < 0 else .12))
    area((-3.5, -4.5, 3.5), (0, 0, 0), 420, 2.2, (1, .9, .75)); area((4, -3.5, 0), (0, 0, 0), 180, 1.6, (.75, .85, 1)); area((0, -5, -3), (0, 0, 0), 90, 3)
    shoot('medals', (0, -7.6, .25), (0, 0, .12), lens=62, exposure=.1)


def solo():
    desert(); rails(-16, 16); loco(0); train_car('tender', -4.7, 0, (-.9, .9))
    assemble('fox', (-1.6, -.50, 2.40), F + .28, .96, look=(0, .02, .05), R=(104, 14, 86, 62), L=(34, 44, -10, 58), squint=.9, hair=HAIR)
    puff((-3.2, -1.0, .75), .5, 10, '#fff6ea', 4); put('cactusA', (-7.5, 7, 0)); area((-3.5, -6, 4), (-1.6, 0, 2.6), 260, 2, (1, .93, .82))
    shoot('solo', (.9, -5.9, 3.0), (-1.25, 0, 2.62), (1000, 720), 48, focus=(-1.6, -.7, 2.8), fstop=1.8)


def online_a():
    desert(); rails(-16, 16); train_car('cargo', 0, 0, (-1.1, 1.1)); put('cactusA', (-3.2, 5, 0), .5, 1.1); put('pole', (4.0, 3.2, 0))
    assemble('raccoon', (1.36, -.02, 2.765), F - .1, 1.0, sit=True, look=(0, .02, -.2), L=(150, 10, 20, 22), R=(16, 36, 0, 40), squint=.9, hair=HAIR); area((-1, -6, 4), (1, 0, 2.8), 230, 2, (1, .93, .82))
    shoot('online_a', (.7, -5.9, 3.0), (1.1, 0, 2.62), (640, 760), 50, focus=(1.1, -.3, 2.9), fstop=1.8)


def online_b():
    sky('#2f66c0', '#cfe6ff', .9); sun((50, 14, 30), 3.6, (1, .95, .88)); ground('#dbe9ff', '#ffffff', bump=.12); rails(-16, 16); train_car('gunwagon', 0, 0, (-1.1, 1.1))
    for i, (x, y) in enumerate([(-6, 6), (-3.4, 8), (-.6, 5.6), (2.4, 7.5), (5.2, 6.2)]): put(['pine', 'pine2'][i % 2], (x, y, 0), i)
    put('rangeSnowA', (0, 40, -2), 0, 1.2); put('cliffSnow', (-9, 15, 0)); put('crystal', (1.6, 3.2, 0), 0, 1.0)
    assemble('rabbit', (-1.0, -.02, 2.60), F + .2, 1.05, look=(0, .02, .3), R=(150, 10, 20, 22), L=(20, 10, 0, 40), squint=.9, hair=HAIR); area((1, -6, 4), (-1, 0, 2.6), 200, 2, (1, .93, .85))
    shoot('online_b', (-.6, -5.9, 2.95), (-1.0, 0, 2.62), (640, 760), 50, focus=(-1.0, -.3, 2.8), fstop=1.8)


def sofa(w=3.5):
    m = Model('sofa'); c, d, g = '#c23a36', '#8f1f27', '#e0a02c'
    m.box((w, .95, .36), d, (0, 0, .36), cls='cloth', bevel=.1, seg=4)
    m.box((w, .9, .3), d, (0, .02, .17), cls='cloth', bevel=.04)
    n = 4
    for i in range(n):
        x = -w / 2 + w / n * (i + .5); m.box((w / n - .02, .92, .26), c, (x, -.06, .62), cls='cloth', bevel=.11, seg=5); m.box((w / n - .02, .3, 1.0), c, (x, .42, 1.1), (-.12, 0, 0), cls='cloth', bevel=.13, seg=5)
        for q in (-.18, .18): m.ball(.035, g, (x + q, .255, 1.2), cls='metal', seg=12)
    for q in (-1, 1): m.box((.36, 1.05, .72), c, (q * (w / 2 + .14), 0, .62), cls='cloth', bevel=.15, seg=5); m.cyl(.2, 1.06, d, (q * (w / 2 + .14), 0, .98), (math.pi / 2, 0, 0), cls='cloth', bevel=.08); m.torus(.13, .02, g, (q * (w / 2 + .14), -.54, .98), (math.pi / 2, 0, 0))
    m.box((w + .6, .1, .1), g, (0, .52, 1.66), (0, 0, 0), cls='metal', bevel=.03)
    for x in (-w / 2, w / 2):
        for y in (-.35, .35): m.lathe([(0, 0), (.06, 0), (.09, .08), (.05, .14), (.08, .2), (0, .2)], g, (x, y, 0), cls='metal')
    return ob(m)


def gang(z=.735, y=-.24, xs=(-1.32, -.45, .45, 1.32)):
    # z is the top of the cushion, every one of them sits exactly on it
    kw = dict(hair=HAIR, sit=True); H = lambda s: z + crew.SEAT * s
    assemble('beaver', (xs[0], y, H(.92)), F + .12, .92, look=(0, .02, .12), L=(20, 40, -30, 66), R=(24, 46, 0, 56), squint=1.1, **kw)
    assemble('fox', (xs[1], y, H(.96)), F, .96, look=(.10, -.04, .1), R=(18, 36, 0, 50), L=(20, 30, -20, 60), squint=1.4, open_=.8, **kw)
    assemble('raccoon', (xs[2], y, H(.94)), F, .94, look=(-.06, .02, -.12), L=(24, 34, -56, 100), R=(18, 40, 0, 44), squint=1., **kw)
    assemble('rabbit', (xs[3], y, H(.94)), F - .12, .94, look=(-.1, -.02, -.15), L=(146, 8, 20, 26), R=(16, 36, 0, 48), squint=.9, **kw)


def local():
    # The saloon car from the inside: panelling, two windows on the desert, one couch
    desert(); m = Model('car')
    for i in range(12): m.plank((.62, .08, 1.35), ['#8f1f27', '#a02a2c', '#851c24'][i % 3], (-3.4 + i * .62, 1.2, .67))
    for x, w in ((-3.55, .7), (-1.15, .3), (1.15, .3), (3.55, .7)): m.box((w, .12, 1.7), '#f3dcae', (x, 1.2, 2.15), bevel=.03)
    m.box((8, .2, .16), '#c98a4a', (0, 1.16, 1.36), cls='wood'); m.box((8, .2, .5), '#c98a4a', (0, 1.16, 3.1), cls='wood')
    for i in range(16): m.plank((8, .5, .1), ['#a5632f', '#b87339', '#955628'][i % 3], (0, 1.2 - i * .5, -.05))
    for x in (-2.25, 0, 2.25):
        for q in (-1, 1): m.box((.26, .1, 1.45), '#ffc94a', (x + q * .92, 1.05, 2.15), cls='cloth', bevel=.05, seg=3, warp=.0)
    ob(m); sofa(); gang()
    r = Model('rug'); r.cyl(1.9, .03, '#0f7f86', (0, -1.0, .015), cls='cloth', s=(1.3, .75, 1)); r.torus(1.7, .03, '#ffc94a', (0, -1.0, .02), cls='cloth', s=(1.3, .75, .5)); ob(r)
    area((0, -5, 4.5), (0, 0, 1.4), 330, 3, (1, .86, .66)); area((-4, -2.5, 2.2), (0, 0, 1.4), 90, 1.4, (1, .75, .5))
    shoot('local', (0, -6.6, 2.05), (0, 0, 1.38), (1000, 720), 48, focus=(0, -.4, 1.6), fstop=3.5)


def text(s, size, at, col, cls='metal', depth=.05):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = depth; c.bevel_depth = depth * .35; c.bevel_resolution = 3; c.align_x = 'CENTER'; c.align_y = 'CENTER'
    for d in (os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../node_modules/@fontsource/gorditas/files'),):
        pass
    o = bpy.data.objects.new('t', c); o.location = at; o.rotation_euler = (math.pi / 2, 0, 0); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new('tm'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*srgb(col), 1); b.inputs['Roughness'].default_value = .35; b.inputs['Metallic'].default_value = .6 if cls == 'metal' else 0; c.materials.append(m); return o


def hat(at, s=1., col='#8a5230', yaw=0, tilt=0):
    m = Model('hat'); m.lathe([(0, .5), (.12, .49), (.24, .53), (.30, .46), (.34, .1), (.36, .03), (.62, .0), (.74, .07), (.76, .05), (.62, -.035), (0, -.03)], col, cls='cloth', seg=48, s=(1, .82, 1)); m.torus(.35, .035, '#d3302c', (0, 0, .09), cls='cloth', s=(1, .82, 1.6)); r = ob(m, at, yaw, s); r.rotation_euler = (tilt, 0, yaw); return r


def wanted():
    sky('#e9a05c', '#ffe6b8', .75); sun((46, 8, -34), 4.4); ground('#d08a4c', '#e8b06c')
    put('cliffSand', (-6, 18, 0), 0, 1.3); put('spireSand', (9, 20, 0)); put('houseA', (0, 8.4, 0)); put('houseB', (6.4, 9, 0)); put('houseC', (-6.2, 9, 0)); rails(-12, 12, 2.4)
    m = Model('stage')
    for i in range(6): m.plank((6.4, .34, .16), ['#a5632f', '#b87339'][i % 2], (0, -.95 + i * .36, .5))
    for x in (-3, 0, 3): m.plank((.24, 1.9, .42), '#7d4a26', (x, 0, .2))
    ob(m); from train import crate, barrel
    g = Model('seats'); crate(g, .84, (.35, .32, .58), .05); ob(g); kw = dict(hair=HAIR); deck = .578; up = lambda s: deck + crew.SOLE * s
    assemble('beaver', (-2.05, -.1, up(1)), F + .2, 1.0, look=(0, 0, .15), R=(36, 40, 10, 60), L=(16, 6, 0, 26), squint=1., tilt=3, **kw)
    assemble('fox', (-.92, 0, up(1.06)), F + .08, 1.06, look=(.08, 0, .06), R=(108, 12, 86, 62), L=(46, -12, 0, 90), squint=.9, tilt=4, **kw)
    assemble('raccoon', (.35, .16, deck + .845 + crew.SEAT), F, 1.0, sit=True, look=(-.05, 0, -.1), L=(18, 38, 0, 44), R=(20, 34, -50, 104), squint=1.2, **kw)
    assemble('rabbit', (1.45, -.05, up(1)), F - .1, 1.0, look=(-.06, 0, -.12), L=(150, 8, 20, 24), R=(46, -12, 0, 90), squint=1., legs_=((14, 26), (0, 0)), **kw)
    b = Model('b'); crate(b, .5, (2.55, 0, .58), .1); barrel(b, (2.55, -.05, 1.08), .38, .85); ob(b); text('?', .95, (2.55, -.12, 2.42), '#ffc129'); hat((2.55, -.12, 2.86), .72, '#74432a', .2, .1)
    area((-3, -7, 5), (0, 0, 1.6), 380, 3, (1, .9, .75))
    shoot('wanted', (.3, -8.8, 2.5), (.25, 0, 1.82), (1120, 720), 50, focus=(0, -.3, 1.7), fstop=3.2)


def works():
    sky('#141640', '#3b3f92', .7); sun((52, 0, -40), 1.3, (.65, .72, 1)); ground('#2b2d66', '#3f4390'); rails(-16, -.6); put('cliffCave', (-4, 14, 0), 0, 1.3); put('cliffCave', (8, 12, 0), 2, 1.3); put('spireCave', (3, 11, 0))
    put('sleeper', (.9, .2, .02), .5); put('sleeper', (1.9, -.4, .02), -.3); put('sleeper', (1.9, -.4, .24), 1.0); put('minecart', (-3.4, 0, .1), 0, 1.15); put('glowcrystal', (5.0, 2.6, 0), 0, 1.4); put('glowcrystal', (-6.4, 3.4, 0), 1, 1.5); put('gold', (3.9, 1.0, 0), 0, 1.2); put('lamp', (-1.9, 1.9, 0), F)
    m = Model('barrier')
    for x in (-1.1, 1.1): m.plank((.16, .16, 1.7), '#8a5a30', (x, 0, .85)); m.plank((.14, .9, .14), '#8a5a30', (x, 0, .07))
    for z in (1.3, .78):
        m.box((2.9, .1, .36), '#ffc129', (0, -.12, z), cls='paint', bevel=.03)
        for i in range(5): m.box((.24, .11, .40), '#2d1033', (-1.2 + i * .6, -.125, z), (0, .5, 0), cls='paint', bevel=.004)
    for x in (-1.1, 1.1): m.cyl(.13, .12, '#2d1033', (x, 0, 1.76), cls='iron'); m.ball(.15, '#ff8a2a', (x, 0, 1.92), cls='glow')
    ob(m, (1.1, -1.35, 0), .12)
    for x in (0, 2.2): point((x, -1.7, 2.0), 70, (1, .5, .15))
    point((-1.7, -.2, 2.9), 160, (1, .75, .4)); area((0, -7, 5), (0, 0, .8), 260, 3, (.75, .8, 1))
    shoot('works', (1.0, -8.4, 2.8), (.2, 0, 1.15), (960, 540), 40, focus=(1, -1.4, 1), fstop=2.8, exposure=.6)


# mini game: one long strip of country, a train and two kinds of track piece
def strip():
    desert(); scatter(['grassDry', 'pebblesSand', 'grassDry'], 80, (-16, 16, -1, 12), 5); put('rockASand', (-12.5, 5, 0)); put('rockBSand', (9, 8, 0), 1); put('cactusA', (-9, 5, 0)); put('cactusB', (6.6, 4, 0)); put('cactusA', (11.5, 7, 0), 1); put('houseA', (-4.6, 9.5, 0)); put('waterTower', (.6, 9, 0)); put('deadtree', (3.6, 6, 0))
    shoot('strip', (0, -15, 5.2), (0, 4, 1.9), (1800, 460), 38)


def side(name, build, size, scale, z):
    sky('#9cc4f0', '#ffe2b8', 1.0); sun((48, 8, -28), 4.4); build(); shoot(name, (0, -20, 20 * .30 + z), (0, 0, z), size, clear=True, ortho=scale)


def lay_train(): side('lay_train', lambda: (loco(1.9), train_car('tender', -2.8, 0, (-.9, .9)), assemble('fox', (.3, -.56, 2.38), F + .5, .95, hair=HAIR)), (1200, 500), 11.2, 2.1)


def lay_track():
    def b():
        for i in range(8): put('sleeper', (-2.73 + i * .78, 0, 0))
        m = Model('r')
        for q in (-.86, .86): m.box((6.3, .24, .05), '#5a5c98', (0, q, .17), cls='metal', bevel=.0); m.box((6.3, .09, .16), '#6d6fae', (0, q, .27), cls='metal', bevel=0); m.box((6.3, .13, .06), '#a9acd8', (0, q, .36), cls='metal', bevel=0)
        ob(m)
    side('lay_track', b, (936, 210), 6.24, .15)


# ---- emblems ---------------------------------------------------------------
def emblem(name, build, scale=2.3, z=0):
    sky('#bcd4ff', '#ffe0b8', .85); area((-3, -4, 4), (0, 0, 0), 330, 1.6, (1, .93, .82)); area((3.5, -2.5, 1), (0, 0, 0), 120, 1.5, (.7, .82, 1)); area((1, 4, 3), (0, 0, 0), 200, 2, (1, .7, .5))
    build(); shoot(name, (-1.6, -6, 1.9), (0, 0, z), (288, 288), clear=True, ortho=scale, samples=90, exposure=-.1)


def e_key():  # telegraph key, for short dispatches
    m = Model('k'); m.box((1.7, .95, .2), '#8a4b26', (0, 0, -.6), cls='wood', bevel=.07); m.box((1.45, .7, .06), '#e0a02c', (0, 0, -.47), cls='metal', bevel=.03)
    for y in (-.22, .22): m.box((.12, .1, .5), '#e0a02c', (.1, y, -.25), cls='metal')
    m.cyl(.06, .56, '#ffcf5a', (.1, 0, -.08), (math.pi / 2, 0, 0), cls='metal'); m.box((1.5, .13, .1), '#ffcf5a', (-.02, 0, -.06), (0, .1, 0), cls='metal', bevel=.03); m.cyl(.07, .26, '#ffcf5a', (-.68, 0, .1), cls='metal'); m.cyl(.3, .13, '#d3302c', (-.68, 0, .26), bevel=.05); m.cyl(.12, .16, '#ffcf5a', (.62, 0, -.36), cls='metal')
    for i in range(3): m.torus(.42 + i * .24, .045, '#0f9c98', (-.68, 0, .42), (math.pi / 2, 0, 0), cls='paint', seg=40) if False else None
    for i, w in enumerate((.12, .34, .12)): m.box((w, .12, .12), '#0fb5ae', ((-.05, .33, .68)[i], 0, .62), bevel=.05)
    ob(m)


def e_camera():  # bellows camera on its stand
    m = Model('c'); m.box((.95, .5, .95), '#8a4b26', (0, .35, .1), cls='wood', bevel=.05)
    for i in range(5): s = .8 - i * .07; m.box((s, .09, s), '#3a1a40' if i % 2 else '#d3302c', (0, .06 - i * .1, .1), cls='cloth', bevel=.03)
    m.box((.62, .08, .62), '#c98a4a', (0, -.44, .1), cls='wood', bevel=.03); m.cyl(.24, .3, '#e0a02c', (0, -.6, .1), (math.pi / 2, 0, 0), cls='metal'); m.torus(.235, .05, '#ffcf5a', (0, -.75, .1), (math.pi / 2, 0, 0)); m.ball(.2, '#17304a', (0, -.7, .1), s=(1, .5, 1), cls='eye'); m.box((.5, .3, .16), '#e0a02c', (.0, .35, .66), cls='metal', bevel=.04)
    for a in (-1, 0, 1): m.tube([(a * .15, .1 + .1 * abs(a), -.42), (a * .62, -.15 + .7 * (a == 0), -1.1)], .055, '#a5632f', 'wood')
    ob(m, (0, 0, .15))


def e_reel():  # film reel and clapper
    m = Model('r'); X = (math.pi / 2, 0, 0)
    m.box((1.5, .14, .95), '#2d1033', (0, 0, -.32), cls='paint', bevel=.04)
    for i in range(3): m.box((1.3, .02, .03), '#fff3da', (0, -.08, -.18 - i * .22), cls='matte')
    for rot, z in ((0, .26), (-.36, .56)):
        t = Model('t'); 
        m.box((1.55, .16, .22), '#fff3da', (0, 0, z) if rot == 0 else (.02, 0, .56), (0, rot, 0), bevel=.03)
        for i in range(4): u = -.55 + i * .37; m.box((.17, .17, .235), '#d3302c', (u * math.cos(rot), 0, (z if rot == 0 else .56) - u * math.sin(rot)), (0, rot + .0, 0), bevel=.01)
    m.cyl(.07, .22, '#ffcf5a', (.72, 0, .27), X, cls='metal'); ob(m)


def e_house():  # the studio's own station house
    put('station', (0, 0, 0), 0, .001); m = Model('h'); m.box((1.3, .8, .85), '#d3302c', (0, 0, -.38), cls='paint', bevel=.03)
    for q in (-1, 1): m.box((1.0, 1.15, .1), '#0f7f86', (q * .38, 0, .28), (0, q * .62, 0), bevel=.03)
    m.box((.62, .7, .62), '#d3302c', (0, 0, .02), (0, math.pi / 4, 0), bevel=.02); m.box((.34, .06, .56), '#fff3da', (0, -.42, -.52), bevel=.02); m.box((.24, .05, .46), '#7d4a26', (0, -.45, -.55), cls='wood')
    for x in (-.45, .45): m.box((.3, .06, .34), '#fff3da', (x, -.41, -.34), bevel=.02); m.box((.2, .05, .24), '#ffd98a', (x, -.44, -.34), cls='glow', bevel=.01)
    m.cyl(.17, .06, '#ffcf5a', (0, -.5, .2), (math.pi / 2, 0, 0), cls='metal'); m.cyl(.13, .07, '#fff6df', (0, -.51, .2), (math.pi / 2, 0, 0), cls='matte'); m.box((.02, .02, .1), '#2d1033', (0, -.56, .24), cls='matte', bevel=0); m.box((.08, .02, .02), '#2d1033', (.03, -.56, .2), cls='matte', bevel=0)
    m.box((.2, .2, .5), '#8f1f27', (.42, .15, .55), bevel=.02); m.box((1.7, 1.2, .1), '#a5632f', (0, -.05, -.84), cls='wood', bevel=.03); ob(m, (0, 0, .1))


def e_talk():  # two speech bubbles
    def bub(c, at, s, flip):
        m = Model('b'); m.box((1.3, .3, .85), c, (0, 0, 0), bevel=.15, seg=6); m.cyl(.22, .24, c, (flip * -.34, 0, -.5), (0, flip * .5 + math.pi, 0), r2=.02, s=(1, .7, 1))
        for x in (-.32, 0, .32): m.ball(.1, '#fff3da', (x, -.16, 0), cls='paint')
        ob(m, at, 0, s)
    bub('#0f9c98', (-.18, .2, .3), 1.0, 1); bub('#ffb01f', (.32, -.25, -.38), .8, -1)


def e_mail():
    m = Model('m'); m.box((1.6, .16, 1.08), '#fff3da', bevel=.05)
    import bmesh
    b = bmesh.new(); y = -.1; vs = [b.verts.new(p) for p in ((-.78, y, .52), (.78, y, .52), (0, y - .05, -.12), (-.78, y + .04, .52), (.78, y + .04, .52), (0, y - .0, -.16))]
    for f in ((0, 2, 1), (3, 4, 5), (0, 3, 5, 2), (1, 2, 5, 4)): b.faces.new([vs[i] for i in f])
    b.normal_update(); m.add(b, 'paint', '#f2d9a4'); m.cyl(.21, .1, '#c02a2c', (0, -.18, -.08), (math.pi / 2, 0, 0), bevel=.04); m.torus(.13, .02, '#e0504a', (0, -.24, -.08), (math.pi / 2, 0, 0), cls='paint')
    m.box((.3, .02, .36), '#0f9c98', (.56, -.085, .28), bevel=.01) if False else None; r = ob(m); r.rotation_euler = (0, -.14, 0)


# ---- the little railway in the menu -------------------------------------------
def flat(name, build, size, scale, x, z, lift=0.):
    sky('#bcd4ff', '#ffe6c4', 1.1); sun((50, 6, -24), 3.6); area((-4, -7, 6), (x, 0, z), 420, 3, (1, .94, .84)); build()
    shoot(name, (x, -20, z + 20 * lift), (x, 0, z), size, clear=True, ortho=scale, samples=140, exposure=.15)


def nav_body():
    def b():
        put('loco', (0, 0, 0)); put('tender', (-4.75, 0, 0)); assemble('fox', (-1.6, -.54, 2.38), F + .45, .95, look=(0, 0, .1), R=(104, 14, 86, 62), L=(34, 44, -10, 58), squint=.9, hair=HAIR)
    flat('nav_body', b, (1140, 456), 11.4, -1.7, 2.25)


def nav_wheel_big(): flat('nav_wheel_big', lambda: put('wheelBig', (0, 0, 0)), (300, 300), 1.40, 0, 0)
def nav_wheel_small(): flat('nav_wheel_small', lambda: put('wheelSmall', (0, 0, 0)), (200, 200), .87, 0, 0)


def nav_track():
    W = 6.24
    def b():
        for i in range(-2, 10): put('sleeper', (-2.73 + i * .78, 0, .06))
        m = Model('r'); rnd = random.Random(5)
        for q in (-.86, .86):
            for h, w, c, z in ((.05, .24, '#5a5c98', .23), (.16, .09, '#6d6fae', .33), (.06, .13, '#d3d6f4', .42)): m.box((W * 1.6, w, h), c, (0, q, z), cls='metal', bevel=0)
        for _ in range(420):  # ballast, repeated so the strip can tile
            x, y, r = rnd.uniform(-W / 2, W / 2), rnd.gauss(0, .85), rnd.uniform(.07, .15); y = max(-1.75, min(1.75, y)); z = .10 - abs(y) * .05
            c = rnd.choice(['#a5806c', '#8b6a62', '#c09a7c', '#77605f']); rot = (rnd.uniform(0, 6), rnd.uniform(0, 6), 0)
            for o in (-W, 0, W):
                if abs(x + o) < W * .62: m.box((r, r * .9, r * .8), c, (x + o, y, z), rot, cls='matte', bevel=r * .22)
        for o in (-W, 0, W): m.box((W, 3.2, .1), '#6b4a3c', (o, 0, .0), cls='matte', bevel=0)
        ob(m)
    flat('nav_track', b, (1248, 300), W, 0, .12, .30)


def signal(go):
    def b():
        m = Model('s'); X = (math.pi / 2, 0, 0)
        m.cyl(.10, 1.7, '#fff3da', (0, 0, .85), cls='paint'); m.cyl(.105, .3, '#2d1033', (0, 0, .5), cls='paint'); m.cyl(.105, .3, '#2d1033', (0, 0, 1.05), cls='paint'); m.box((.62, .5, .16), '#8a4b26', (0, 0, .06), cls='wood', bevel=.05)
        m.cyl(.50, .16, '#2d1033', (0, 0, 2.0), X, cls='iron', bevel=.05, seg=48); m.torus(.46, .07, '#ffcf5a', (0, -.08, 2.0), X, seg=48); m.cyl(.36, .1, '#1fd08a' if go else '#8f2430', (0, -.08, 2.0), X, cls='glow' if go else 'paint', bevel=.04, seg=40); m.ball(.13, '#ffffff', (-.12, -.15, 2.13), s=(1, .3, .7), cls='glow' if go else 'paint')
        m.lathe([(.12, 0), (.16, .06), (.05, .16), (0, .2)], '#e0a02c', (0, 0, 2.48), cls='metal'); ob(m)
    flat('nav_go' if go else 'nav_stop', b, (160, 400), 1.12 * 2.5, 0, 1.36)


SHOTS = dict(nav_body=nav_body, nav_wheel_big=nav_wheel_big, nav_wheel_small=nav_wheel_small, nav_track=nav_track, nav_go=lambda: signal(True), nav_stop=lambda: signal(False), protect=protect, craft=craft, deliver=deliver, medals=medals, solo=solo, online_a=online_a, online_b=online_b, local=local, wanted=wanted, works=works, strip=strip, lay_train=lay_train, lay_track=lay_track, **{k: (lambda k=k: emblem(k, globals()[k])) for k in ('e_key', 'e_camera', 'e_reel', 'e_house', 'e_talk', 'e_mail')})
if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if a in SHOTS] or list(SHOTS)
    for n in want:
        open_kit()
        try: SHOTS[n]()
        except Exception: import traceback; traceback.print_exc()
