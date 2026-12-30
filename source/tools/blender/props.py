import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib
import train as T  # crate() and barrel() are shared

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/built.bin')
random.seed(21)
reset()
R = []
done = lambda m, ground=True, **k: R.append(m.build(ground=ground, **{'dist': 1.4, 'samples': 16, **k}))
WOOD, WOODD, WOODL, IRON, BRASS = '#94603a', '#5f3a24', '#bd8652', '#4a4660', '#f2a51c'
SAND = ('#c4623a', '#f0ab78', '#eaa26a')       # side, worn edge, top
MOSS = ('#5a5a42', '#a5a86a', '#7fa03c')
SNOW = ('#8d8494', '#ffffff', '#f3f8ff')
CAVE = ('#545a96', '#9aa3e0', '#6f77b8')


def slab(m, r, h, p, pal, seed, n=9, taper=.86, sx=1., sy=1., bevel=.026, lean=0):
    """Flat topped irregular plate, the building block of mesas and cliffs."""
    rnd = random.Random(seed)
    b = bmesh.new()
    a0 = rnd.random() * 6
    for i in range(n):
        a = a0 + 2 * math.pi * (i + rnd.uniform(-.28, .28)) / n
        k = rnd.uniform(.86, 1.08)
        for z, q in ((0, 1.), (h, taper)):
            b.verts.new((math.cos(a) * r * k * q * sx + lean * z, math.sin(a) * r * k * q * sy, z + (rnd.uniform(-.02, .02) * h if z == h else 0)))
    bmesh.ops.convex_hull(b, input=b.verts[:])
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(8), verts=b.verts[:], edges=b.edges[:])
    bmesh.ops.bevel(b, geom=[e for e in b.edges if min(v.co.z for v in e.verts) > .01], offset=min(bevel * r, h * .22), segments=2, profile=.5, affect='EDGES', material=1, clamp_overlap=True)
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); b.normal_update()
    c, e, t = map(srgb, pal)
    k0 = rnd.uniform(.92, 1.08)

    def fn(co, nn):
        g = k0 * (.72 + .30 * max(0, min(1, co.z / h)))
        return tuple(x * g for x in (mix(c, t, max(0, min(1, (nn.z - .6) * 3.2)))))
    hi = b.copy()
    for f in [f for f in hi.faces if f.material_index != 1]: hi.faces.remove(f)
    for f in [f for f in b.faces if f.material_index == 1]: b.faces.remove(f)
    m.add(b, 'rock', fn, xf(p)); m.add(hi, 'rock', lambda co, nn: mix(fn(co, nn), e, .5 if nn.z > .3 else .13), xf(p))


# -------------------------------------------------------------------- desert
def ribbed(m, a, b, r, ribs=10, seg=12, c='#5f9e3c', c2='#a7cf5a', spikes=True, up=None):
    """Pleated cactus limb along a polyline with a domed tip."""
    pts = [Vector(q) for q in a]
    n = len(pts); B = bmesh.new(); rings = []; cols = {}
    k = ribs * 4
    t = (pts[1] - pts[0]).normalized(); nn = t.orthogonal().normalized()
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); nn = (nn - t * nn.dot(t)).normalized(); mm = t.cross(nn)
        rr = r[i]; ring = []
        for j in range(k):
            an = 2 * math.pi * j / k; w = 1 + .13 * math.cos(an * ribs)
            v = B.verts.new(p + (nn * math.cos(an) + mm * math.sin(an)) * rr * w); ring.append(v); cols[v] = .5 + .5 * math.cos(an * ribs)
        rings.append(ring)
        if spikes and 0 < i < n - 1 and rr > .08:
            for j in range(0, ribs):
                an = 2 * math.pi * j / ribs + 0; d = nn * math.cos(an) + mm * math.sin(an); q = p + d * rr * 1.12
                m.tube([q, q + (d + t * random.uniform(-.4, .6)) * .075], [.013, .002], '#fff0c0', 'matte', 3)
    for A, C in zip(rings, rings[1:]):
        for j in range(k): B.faces.new([A[j], A[(j + 1) % k], C[(j + 1) % k], C[j]])
    B.faces.new(rings[-1]); B.normal_update()
    lay = {tuple(round(x, 5) for x in v.co): q for v, q in cols.items()}
    m.add(B, 'matte', lambda co, no: mix(c, c2, lay.get(tuple(round(x, 5) for x in co), .5) * .8))


def dome(p0, p1, r, n=9):
    p0, p1 = Vector(p0), Vector(p1); P, Q = [], []
    for i in range(n):
        t = i / (n - 1); P.append(p0.lerp(p1, t)); Q.append(r * (.86 + .2 * math.sin(math.pi * min(t * 1.1, 1))) * (1 if t < .8 else math.sqrt(max(.012, 1 - ((t - .8) / .2) ** 2))))
    return P, Q


m = Model('cactusA')
P, Q = dome((0, 0, -.1), (0, 0, 3.0), .36, 12); ribbed(m, P, None, Q, 11)
for s, z, h, r in ((1, 1.05, 1.25, .21), (-1, 1.45, .95, .19)):
    arc = [(s * .25, 0, z), (s * .5, 0, z - .02), (s * .72, 0, z + .08), (s * .82, 0, z + .28)] + [(s * .84, 0, z + .28 + h * k / 5) for k in range(1, 6)]
    rr = [r * .8, r * .95, r, r, r, r, r, r * .8, r * .25]; ribbed(m, arc, None, rr, 8)
for q in ((0, 0, 2.98), (.84, 0, 2.58), (.1, -.12, 2.92)):
    for k in range(6): m.ball(.075, '#ff5f86', (q[0] + math.cos(k * 1.05) * .07, q[1] + math.sin(k * 1.05) * .07, q[2] + .04), s=(1, 1, .6), cls='matte', seg=8)
    m.ball(.05, '#ffd24a', (q[0], q[1], q[2] + .07), cls='matte', seg=8)
done(m, dist=.7)
m = Model('cactusB')
for x, y, h, r, lx in ((0, 0, 1.25, .34, .04), (.55, .15, .85, .27, .14), (-.48, .2, .95, .28, -.12), (.1, -.42, .62, .24, .05)):
    P, Q = dome((x, y, -.08), (x + lx, y, h), r, 8); ribbed(m, P, None, Q, 9, c='#7f9a34', c2='#c9d062')
done(m, dist=.6)


def blade(m, p, a, L, w, bend, cols, cls='leaf', lift=.9, seg=5, fold=.25):
    """Curved leaf strip with a mid fold. Colour runs from base to tip."""
    d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
    V, C = [], []
    for i in range(seg + 1):
        t = i / seg; th = lift - bend * t
        if i == 0: q = Vector(p)
        else: q = q + (d * math.cos(th) + Vector((0, 0, math.sin(th)))) * L / seg
        ww = w * (math.sin(math.pi * min(1, .18 + t * .82)) ** .7 if t < 1 else .02)
        up = Vector((0, 0, 1)) * ww * fold
        V += [q - s * ww + up, q.copy(), q + s * ww + up]; c = mix(cols[0], cols[1], t); C += [c, tint(c, .78), c]
    F = []
    for i in range(seg):
        k = i * 3; F += [[k, k + 1, k + 4, k + 3], [k + 1, k + 2, k + 5, k + 4]]
    m.raw(V, F, C, cls)


m = Model('agave')
for i in range(17):
    ring = i // 6; blade(m, (0, 0, .05), i * 2.4, .95 - ring * .15, .11, .55 - ring * .2, ('#1f7f78', '#6fd6bd'), lift=.45 + ring * .42, fold=.55)
done(m, dist=.4)
def tuft(name, cols, n, L, w, spread, flower=None):
    m = Model(name)
    for i in range(n):
        a = i * 2.4; r = spread * math.sqrt(i / n)
        blade(m, (math.cos(a) * r, math.sin(a) * r, -.02), a + random.uniform(-.5, .5), L * random.uniform(.65, 1.15), w, random.uniform(.5, 1.0), cols, lift=random.uniform(1.15, 1.45), seg=3)
    if flower:
        for i in range(3):
            a = i * 2.1; p = Vector((math.cos(a) * .12, math.sin(a) * .12, L * (.8 + .15 * i)))
            m.tube([(p.x * .3, p.y * .3, 0), p], .008, cols[0], 'leaf', 4)
            for k in range(5): m.ball(.035, flower, p + Vector((math.cos(k * 1.257) * .042, math.sin(k * 1.257) * .042, 0)), s=(1, 1, .5), cls='leaf', seg=6)
            m.ball(.025, '#ffd24a', p + Vector((0, 0, .015)), cls='leaf', seg=6)
    R.append(m.build(ao=False))
tuft('grassDry', ('#b98232', '#f2cf74'), 13, .42, .022, .14); tuft('grass', ('#3f7a24', '#a8cf46'), 15, .40, .026, .16); tuft('flowers', ('#3f7a24', '#8fc23e'), 9, .34, .024, .13, '#fff4f0'); tuft('grassNight', ('#3a3f7a', '#8a7fc0'), 13, .40, .022, .15)
m = Model('fern')
for i in range(9): blade(m, (0, 0, 0), i * 2.4, .85, .15, 1.35, ('#2c6b35', '#7fbf4a'), lift=1.15 - (i % 3) * .2, seg=6, fold=.35)
done(m, dist=.4)


def branch(m, p, d, L, r, depth, c):
    d = Vector(d).normalized(); pts, rr = [Vector(p)], [r]
    for i in range(4):
        d = (d + Vector([random.uniform(-.28, .28) for _ in range(3)]) + Vector((0, 0, .08))).normalized(); pts.append(pts[-1] + d * L / 4); rr.append(r * (1 - .19 * (i + 1)))
    m.tube(pts, rr, c, 'wood', 8 if depth else 6, 'z')
    if depth:
        for i in range(3):
            a = random.random() * 6.3; branch(m, pts[2 + i % 3], d * .7 + Vector((math.cos(a + i * 2), math.sin(a + i * 2), .35)), L * .58, rr[2] * .62, depth - 1, c)
m = Model('deadtree'); branch(m, (0, 0, -.1), (.1, 0, 1), 2.4, .26, 2, '#6b4034')
for i in range(5): m.tube([(0, 0, .2), (math.cos(i * 1.26) * .35, math.sin(i * 1.26) * .35, .08), (math.cos(i * 1.26) * .75, math.sin(i * 1.26) * .75, -.08)], [.15, .11, .03], '#5c352b', 'wood', 7)
done(m)

# --------------------------------------------------------------------- swamp
def trunk(m, h, r, c):
    pts = [(math.sin(i * .8) * .10, math.cos(i * .9) * .08, h * i / 6 - .1) for i in range(7)]
    m.tube(pts, [r * 1.5, r * 1.1, r, r * .92, r * .85, r * .8, r * .6], c, 'wood', 14, 'z')
    for i in range(6):
        a = i * 1.05; m.tube([(0, 0, .45), (math.cos(a) * r * 1.5, math.sin(a) * r * 1.5, .14), (math.cos(a) * r * 3, math.sin(a) * r * 3, -.1)], [r * .7, r * .5, r * .12], c, 'wood', 7, 'z')
m = Model('tree'); trunk(m, 2.9, .30, '#6a452c')
G = ['#3c8a34', '#58a83c', '#7cc046', '#2f7434']
for i, (x, y, z, r) in enumerate(((0, 0, 3.5, 1.35), (1.1, .2, 3.1, .95), (-1.05, .25, 3.2, 1.0), (.25, -.85, 3.0, .85), (.1, .9, 3.3, .9), (.2, 0, 4.35, .9))):
    m.ball(r * .86, '#2f6b2c', (x, y, z), s=(1, 1, .82), cls='leaf', seg=12); m.leaves((x, y, z), r, 105, .52, G, (1, 1, .84), seed=i)
done(m, dist=1.6, strength=.7)
m = Model('bush')
for i, (x, y, z, r) in enumerate(((0, 0, .38, .55), (.48, .1, .28, .40), (-.42, .15, .3, .42))):
    m.ball(r * .85, '#2f6b2c', (x, y, z), cls='leaf', seg=10); m.leaves((x, y, z), r, 62, .30, G[:3], (1, 1, .9), seed=i + 9, low=-.6)
done(m, dist=.7, strength=.7)
m = Model('reeds')
for i in range(9):
    a = i * 2.4; r = .1 * math.sqrt(i); x, y = math.cos(a) * r * 1.6, math.sin(a) * r * 1.6; h = random.uniform(1.1, 1.7); l = random.uniform(-.12, .12)
    if i % 2 == 0:
        m.tube([(x, y, -.1), (x + l * .4, y, h * .5), (x + l, y, h)], .018, '#5f9434', 'leaf', 5); m.lathe([(0, 0), (.055, .03), (.062, .15), (.055, .33), (0, .37)], '#8a4a26', (x + l, y, h - .05), cls='matte', seg=10).tube([(x + l, y, h + .3), (x + l, y, h + .48)], .008, '#d9b26c', 'leaf', 4)
    blade(m, (x, y, -.1), a, 1.35, .045, .55, ('#3a7a2c', '#a5cf50'), lift=1.4, seg=5)
done(m, dist=.3)
m = Model('lily')
for i, (x, y, r) in enumerate(((0, 0, .42), (.72, .22, .30), (-.5, .52, .26), (.2, -.66, .32))):
    b = bmesh.new(); c = b.verts.new((0, 0, 0)); a0 = random.random() * 6; k = 20
    ring = [b.verts.new((math.cos(a0 + j * 5.75 / k) * r, math.sin(a0 + j * 5.75 / k) * r, .035 + .012 * math.sin(j * 1.7))) for j in range(k + 1)]
    for p, q in zip(ring, ring[1:]): b.faces.new([c, p, q])
    b.normal_update(); m.add(b, 'leaf', lambda co, n, r=r: mix('#3f8f3a', '#9fd04e', min(1, co.xy.length / r)), xf((x, y, .02)))
for k in range(16):
    ring = k // 6; blade(m, (0, .02, .05), k * 2.4 / 2.4 * 1.05 + ring, .24 - ring * .045, .055, .1, ('#ff9fc4', '#fff0f6'), lift=.35 + ring * .45, seg=3, fold=.5)
m.ball(.045, '#ffd24a', (0, .02, .12), cls='leaf', seg=8); R.append(m.build(ao=False))
m = Model('stump')
m.lathe([(.36, -.1), (.30, .1), (.27, .34), (.265, .38), (.22, .40), (.215, .385), (0, .385)], '#7a4e2e', cls='wood', seg=20, uv='z').cyl(.21, .02, '#e0ab6a', (0, 0, .392), cls='wood', seg=20)
for r in (.07, .13, .18): m.torus(r, .008, '#a8713c', (0, 0, .402), cls='wood', seg=20, sub=4)
for i in range(5): m.tube([(math.cos(i * 1.26) * .2, math.sin(i * 1.26) * .2, .16), (math.cos(i * 1.26) * .5, math.sin(i * 1.26) * .5, .03), (math.cos(i * 1.26) * .75, math.sin(i * 1.26) * .75, -.1)], [.12, .085, .02], '#6a4227', 'wood', 7)
done(m, dist=.5)

# ----------------------------------------------------------------------- ice
m = Model('crystal')
rnd = random.Random(5)
for i in range(13):
    a = i * 2.4; tilt = .12 + .085 * i ** .8; L = (2.5 - i * .125) * rnd.uniform(.8, 1.1); r = .30 - i * .011
    prof = [(r * .8, 0), (r, L * .3), (r * .92, L * .72), (.015, L)]
    b = Model('q'); b.lathe(prof, '#4f9be8', seg=6, cls='ice', cap=False)
    bb = b.bms['ice']; bb.transform(Matrix.Translation((math.cos(a) * .05 * i ** .8, math.sin(a) * .05 * i ** .8, -.12)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(rnd.random(), 4, 'Z'))
    bmesh.ops.bevel(bb, geom=bb.edges[:], offset=.018, segments=1, affect='EDGES', material=1); bb.normal_update()
    lay = bb.loops.layers.float_color['Col']; k = rnd.uniform(.85, 1.1)
    for f in bb.faces:
        for l in f.loops:
            t = max(0, min(1, l.vert.co.z / 2.3)); l[lay] = (*(mix(tint('#2f6fd0', k), '#a9e0ff', t) if f.material_index != 1 else srgb('#e6f8ff')), 1)
    t = bpy.data.meshes.new('t'); bb.to_mesh(t); bb.free(); m.bm('ice').from_mesh(t)
done(m, dist=.8, strength=.6)
m = Model('snowmound')
V, F, C = organic([('s', (0, 0, 0), (1.5, 1.05, .52), '#f6fbff', .3), ('s', (1.05, .35, 0), (.95, .8, .36), '#f6fbff', .3), ('s', (-1.1, .25, 0), (.85, .7, .33), '#f6fbff', .3), ('s', (-.2, -.5, .1), (.9, .55, .3), '#f6fbff', .3)], .07, tris=520, smooth=4); m.raw(V, F, C, 'matte'); done(m, dist=.8, strength=.4)
m = Model('pine')
m.tube([(0, 0, -.1), (0, 0, 1.2), (0, 0, 3.2)], [.24, .17, .05], '#6a4630', 'wood', 10, 'z')
rnd = random.Random(2)
for lv in range(7):
    z0 = .75 + lv * .47; rad = 1.18 * (1 - lv / 7.6); k = max(6, int(15 - lv * 1.4))
    for i in range(k):
        a = 2 * math.pi * (i + (lv % 2) * .5) / k + rnd.uniform(-.1, .1); g = rnd.uniform(.85, 1.15)
        blade(m, (math.cos(a) * .05, math.sin(a) * .05, z0 + .36), a, rad * rnd.uniform(.92, 1.08), .27 * (1 - lv * .085), .28, (tint('#1c5a48', g), tint('#4fa56a', g)), lift=-.30, seg=4, fold=.42)
        if (i + lv) % 2 == 0:
            b = Vector((math.cos(a), math.sin(a), 0)) * rad * .58; m.ball(.19 * (1 - lv * .07), '#ffffff', (b.x, b.y, z0 + .235), s=(1.25, 1.25, .42), cls='matte', seg=10)
blade_top = m.ball(.13, '#ffffff', (0, 0, 4.12), s=(1, 1, 1.5), cls='matte', seg=10); done(m, dist=1.0, strength=.7)


def windowed(m, x, y, z, w=.72, h=.85, glow='#ffc765'):
    m.box((w, .06, h), glow, (x, y, z), cls='glow', bevel=.01)
    for dx in (-w / 2, 0, w / 2): m.plank((.07 if dx else .04, .12, h + .1), WOODL, (x + dx, y - .02, z))
    for dz in (-h / 2, 0, h / 2): m.plank((w + .16 if dz else w, .13, .08 if dz else .04), WOODL, (x, y - .02, z + dz))
    m.plank((w + .28, .24, .07), WOOD, (x, y - .06, z - h / 2 - .06))


def boards(m, w, h, y, z0, col, gap=.012, holes=()):
    z = z0; i = 0
    while z < z0 + h - .02:
        q = min(.27, z0 + h - z)
        xs = [(-w / 2, w / 2)]
        for hx, hz, hw, hh in holes:
            if hz - hh / 2 < z + q * .5 < hz + hh / 2:
                nx = []
                for a, b in xs:
                    if a < hx - hw / 2 < b: nx.append((a, hx - hw / 2))
                    if a < hx + hw / 2 < b: nx.append((hx + hw / 2, b))
                    if b <= hx - hw / 2 or a >= hx + hw / 2: nx.append((a, b))
                xs = nx
        for a, b in xs: m.plank((b - a, .09, q - gap), col, ((a + b) / 2, y, z + q / 2), warp=.006)
        z += q; i += 1


def saloon(name, col, trim, w, h, balcony, gable):
    m = Model(name)
    holes = [(0, 1.45, 1.15, 2.3), (-w * .33, 1.75, .8, .95), (w * .33, 1.75, .8, .95)]
    if h > 5: holes += [(x, 4.05, .8, .95) for x in (-w * .3, 0, w * .3)]
    boards(m, w, h, 0, .35, col, holes=holes)
    for s in (-1, 1):
        m.box((.1, 3.4, h - .5), tint(col, .82), (s * w / 2, 1.75, .35 + (h - .5) / 2), cls='wood', uv='y', bevel=.02); m.plank((.2, .16, h + .1), trim, (s * w / 2, -.02, .35 + h / 2))
    m.box((w - .1, 3.2, .1), WOODD, (0, 1.7, h - .15), cls='wood', uv='x').box((w - .2, .1, h - .4), '#2a1a20', (0, .9, h / 2 + .2), cls='matte')
    for x, z in [(-w * .33, 1.75), (w * .33, 1.75)] + ([(x, 4.05) for x in (-w * .3, 0, w * .3)] if h > 5 else []): windowed(m, x, -.03, z)
    # swing doors
    for s in (-1, 1):
        m.plank((.1, .16, 2.35), trim, (s * .62, -.03, 1.5))
        for k in range(5): m.plank((.46, .05, .16), WOODL, (s * .29, -.1, .95 + k * .2), (.35, 0, 0))
        for dx in (.05, .53): m.plank((.06, .08, 1.15), WOOD, (s * dx, -.1, 1.35))
    m.plank((1.45, .2, .16), trim, (0, -.04, 2.72))
    # cornice and sign board
    m.plank((w + .4, .34, .2), trim, (0, -.1, h + .38)); m.plank((w + .2, .22, .14), tint(trim, .8), (0, -.06, h + .22))
    for k in range(int(w / .5) + 1): m.box((.12, .2, .22), tint(trim, 1.15), (-w / 2 + .1 + k * (w - .2) / int(w / .5), -.16, h + .1), cls='wood', uv='z', bevel=.02)
    if gable:
        for k in range(5): m.plank((w * (.62 - k * .11), .1, .26), col, (0, 0, h + .58 + k * .26))
        m.plank((w * .72, .2, .12), trim, (0, -.05, h + .5))
    zb = h * .56 if h > 5 else 3.0
    m.plank((w * .62, .1, .62), tint(trim, 1.25), (0, -.12, zb + (.6 if h <= 5 else 0) - (0 if h <= 5 else .02))) if h <= 5 else None
    # porch
    for k in range(9): m.plank((w + .1, .235, .1), WOOD, (0, -.2 - k * .24, .32))
    for s in (-1, 1): m.box((.1, 2.1, .3), WOODD, (s * w / 2, -1.15, .15), cls='wood', uv='y')
    m.plank((w, .1, .28), WOODD, (0, -2.2, .16)); m.plank((1.5, .3, .1), WOOD, (0, -2.45, .13))
    px = [-w / 2 + .1, -.85, .85, w / 2 - .1]
    for x in px:
        m.plank((.15, .15, 2.55), trim, (x, -2.05, 1.62)); m.plank((.3, .3, .12), tint(trim, .85), (x, -2.05, 2.84))
        for s in (-1, 1): m.plank((.42, .07, .08), trim, (x + s * .18, -2.05, 2.66), (0, s * .8, 0))
    for a, b in ((px[0], px[1]), (px[2], px[3])):
        m.plank((b - a, .1, .1), trim, ((a + b) / 2, -2.05, 1.16)); m.plank((b - a, .08, .08), trim, ((a + b) / 2, -2.05, .52))
        n = int((b - a) / .2)
        for k in range(1, n): m.lathe([(.03, 0), (.04, .1), (.025, .2), (.045, .32), (.025, .46), (.035, .6)], tint(trim, 1.15), (a + (b - a) * k / n, -2.05, .54), cls='wood', seg=6, uv='z')
    if balcony:
        for k in range(8): m.plank((w + .2, .26, .09), WOOD, (0, -.15 - k * .27, 2.98))
        for x in px: m.plank((.13, .13, 1.0), trim, (x, -2.05, 3.5))
        for z in (3.34, 3.98): m.plank((w, .1, .09), trim, (0, -2.05, z))
        for k in range(1, int(w / .24)): m.plank((.05, .05, .62), tint(trim, 1.12), (-w / 2 + k * .24, -2.05, 3.64))
    else:  # shingled awning
        for r in range(5):
            for k in range(int(w / .34) + 1):
                m.plank((.32, .52, .05), tint('#8a4a38', random.uniform(.85, 1.2)), (-w / 2 + .1 + k * .34 + (r % 2) * .16 - .08, -.25 - r * .46, 3.32 - r * .115), (.24, 0, random.uniform(-.03, .03)))
    for s in (-1, 1): m.cyl(.07, .18, '#ffd98a', (s * .95, -.32, 2.35), cls='glow', seg=10).lathe([(.13, 0), (.05, .1), (0, .12)], IRON, (s * .95, -.32, 2.43), cls='iron', seg=12).box((.04, .3, .04), IRON, (s * .95, -.18, 2.52), cls='iron', bevel=.01)
    T.barrel(m, (-w / 2 + .5, -1.5, .37), .3, .8, '#a06634'); T.crate(m, .62, (w / 2 - .55, -1.4, .37), .3)
    done(m, dist=1.3)
lib.CUT = .75
saloon('houseA', '#b9774a', '#e9cfa4', 5.4, 5.6, True, False); saloon('houseB', '#5d8f92', '#f0dcb4', 4.6, 4.4, False, True); saloon('houseC', '#c4583c', '#f3d79c', 5.0, 5.2, True, True)

lib.CUT = .3
m = Model('cabin')  # log cabin with snow on the roof
for z in range(7):
    for y in (0, 2.8): m.tube([(-2.35, y, .22 + z * .3), (-.62 if y == 0 and z < 6 else 2.35, y, .22 + z * .3)], .165, tint('#8e5a36', random.uniform(.85, 1.15)), 'wood', 10, 'x')
    if z < 6: m.tube([(.62, 0, .22 + z * .3), (2.35, 0, .22 + z * .3)], .165, tint('#8e5a36', random.uniform(.85, 1.15)), 'wood', 10, 'x')
    for x in (-2.05, 2.05): m.tube([(x, -.3, .36 + z * .3), (x, 3.1, .36 + z * .3)], .16, tint('#7f4f30', random.uniform(.85, 1.15)), 'wood', 10, 'y')
m.box((1.15, .12, 1.9), WOODD, (0, 0, .95), cls='wood', uv='z'); windowed(m, -1.35, -.17, 1.35, .6, .6); windowed(m, 1.35, -.17, 1.35, .6, .6)
for s in (-1, 1):
    for k in range(11): m.plank((.44, 2.55, .08), '#6e4634', (-2.2 + k * .44, 1.4 + s * 1.05, 2.92), (-s * .62, 0, 0))
    V, F, C = organic([('s', (x, 0, 0), (.75, 1.1, .17), '#fbfeff', .2) for x in np.linspace(-1.9, 1.9, 6)] + [('s', (x + .2, -s * -.95, -.02), (.45, .4, .15), '#fbfeff', .15) for x in np.linspace(-1.8, 1.7, 5)], .075, tris=900, smooth=3); m.raw(V, F, C, 'matte', xf((0, 1.4 + s * .98, 3.03), (-s * .62, 0, 0)))
for s in (0, 2.8):
    for z in range(5): m.tube([(-2.0 + z * .42, s, 2.32 + z * .27), (2.0 - z * .42, s, 2.32 + z * .27)], .15, '#875433', 'wood', 9, 'x')
for i in range(26): m.rock((.17, .17, .12), '#8d8494', '#c8c0cc', (1.45 + (i % 2) * .27 - .13, 2.0 + (i // 2 % 2) * .27, 2.7 + (i // 4) * .19), n=10, seed=i)
done(m)

# ---------------------------------------------------------------------- mine
m = Model('gold')
m.rock((.75, .6, .42), CAVE[0], CAVE[1], (0, 0, .15), n=14, seed=3)
for i in range(11):
    a = i * 2.4; r = .1 * math.sqrt(i) * 1.3; s = .27 - i * .011; m.rock((s, s * .8, s * 1.05), '#f0a010', '#fff0a0', (math.cos(a) * r, math.sin(a) * r, .55 - r * .5), (a, .4, 0), n=10, top='#ffd23c', seed=i, cls='metal', bevel=.05)
done(m, dist=.5, strength=.6)
m = Model('glowcrystal')
for i in range(7):
    a = i * 2.4; L = 1.25 - i * .12; b = Model('q'); b.lathe([(.12, 0), (.15, L * .3), (.12, L * .7), (.01, L)], '#38e0c0', seg=6, cls='glow', cap=False); bb = b.bms['glow']; bb.transform(Matrix.Translation((math.cos(a) * .06 * i, math.sin(a) * .06 * i, -.05)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.1 + .1 * i, 4, 'Y'))
    lay = bb.loops.layers.float_color['Col']
    for f in bb.faces:
        for l in f.loops: l[lay] = (*mix('#0c7f86', '#7dffe0', max(0, min(1, l.vert.co.z / 1.1))), 1)
    t = bpy.data.meshes.new('t'); bb.to_mesh(t); bb.free(); m.bm('glow').from_mesh(t)
m.rock((.5, .42, .22), CAVE[0], CAVE[1], (0, 0, .05), n=12, seed=9); R.append(m.build(ground=True, dist=.4, strength=.5))
m = Model('portal')  # spans the track, which runs along x
for s in (-1, 1):
    m.box((.5, .5, 5.6), '#7f5130', (0, s * 2.6, 2.7), (s * .05, 0, 0), 'wood', .05, uv='z', warp=.02).box((.34, .34, 2.2), WOOD, (0, s * 1.85, 4.55), (s * .82, 0, 0), 'wood', .04, uv='z')
    m.box((.8, .8, .5), CAVE[0], (0, s * 2.72, .1), cls='rock', bevel=.08)
    for z in (1.2, 4.9): m.box((.56, .56, .13), IRON, (0, s * (2.6 - z * .05 + .1), z), cls='iron', bevel=.02)
    m.tube([(.0, s * 1.35, 5.15), (0, s * 1.35, 4.75)], .015, IRON, 'iron', 5).cyl(.11, .24, '#ffc765', (0, s * 1.35, 4.55), cls='glow', seg=12).cyl(.14, .05, IRON, (0, s * 1.35, 4.7), cls='iron', seg=12).cyl(.14, .05, IRON, (0, s * 1.35, 4.42), cls='iron', seg=12)
m.box((.6, 6.6, .55), '#74482a', (0, 0, 5.45), cls='wood', uv='y', bevel=.05, warp=.02)
for k in range(7): m.plank((1.5, .5, .1), WOOD, (random.uniform(-.1, .1), -2.6 + k * .87, 5.78))
done(m)
m = Model('minecart')
for x in (-.42, .42):
    for y in (-.45, .45): m.cyl(.2, .1, IRON, (x, y, .2), (math.pi / 2, 0, 0), 'iron', seg=18).cyl(.07, .14, BRASS, (x, y, .2), (math.pi / 2, 0, 0), 'metal', seg=10)
m.box((1.3, .8, .7), '#5a5570', (0, 0, .75), cls='iron', bevel=.05, taper=None).box((1.4, .92, .1), '#c9322a', (0, 0, 1.1), bevel=.03).box((1.2, .72, .1), '#1c1828', (0, 0, 1.12), cls='matte')
for i in range(12): a = i * 2.4; m.rock((.2, .17, .16), '#f0a010', '#fff0a0', (math.cos(a) * .12 * math.sqrt(i) * 1.2, math.sin(a) * .09 * math.sqrt(i), 1.2 + .12 * (1 - i / 12)), (a, 0, 0), n=10, top='#ffd23c', seed=i, cls='metal', bevel=.05)
done(m, dist=.6)

# ------------------------------------------------------------- railway things
lib.CUT = .9
m = Model('sleeper')
m.box((.40, 2.55, .2), '#8c5a38', (0, 0, .08), cls='wood', uv='y', bevel=.035, warp=.014, edge='#c08a58')
for y in (-.86, .86):
    m.box((.30, .34, .035), IRON, (0, y, .195), cls='iron', bevel=.01, seg=1)
    for dx in (-.09, .09): m.box((.05, .05, .06), '#75708c', (dx, y + (.12 if dx > 0 else -.12), .225), cls='iron', bevel=.012, seg=1)
done(m, dist=.4, strength=.6)
lib.CUT = .6
m = Model('trestle')  # one 3 unit bay of a timber bridge, track along x, deck at z 0
for y in (-.86, .86): m.box((3.0, .34, .42), '#7f5130', (0, y, -.26), cls='wood', uv='x', bevel=.04)
for s in (-1, 1):
    m.box((.32, .32, 9.4), '#7f5130', (0, s * 1.55, -5.0), (s * .14, 0, 0), 'wood', .04, uv='z'); m.box((.26, .26, 9.2), '#8c5a38', (0, s * .62, -5.0), (s * .03, 0, 0), 'wood', .04, uv='z')
    m.plank((3.0, .1, .2), WOODL, (0, s * 1.62, .72)); m.plank((.13, .13, 1.0), WOOD, (0, s * 1.62, .3))
m.box((.42, 3.7, .36), '#74482a', (0, 0, -.62), cls='wood', uv='y', bevel=.04)
for k in range(3):
    z = -2.2 - k * 2.7; w = 1.35 + k * .4
    m.box((.2, w * 2 + .9, .26), '#8c5a38', (0, 0, z), cls='wood', uv='y', bevel=.03)
    for s in (-1, 1): m.box((.1, w * 2.35, .18), WOODL, (s * .16, 0, z + 1.2), (s * .80, 0, 0), 'wood', .025, uv='y'); m.box((3.05, .12, .18), WOODD, (0, s * (w + .25), z), cls='wood', uv='x', bevel=.025)
    for s in (-1, 1): m.box((3.6, .1, .15), WOOD, (0, s * (w + .1), z + 1.3), (0, s * .72, 0), 'wood', .025, uv='x')
R.append(m.build(dist=1.0, samples=16))
m = Model('fence')
for x in (-1.45, 0): m.box((.2, .2, 1.3), WOOD, (x, 0, .6), (random.uniform(-.05, .05), random.uniform(-.05, .05), .1), 'wood', .04, uv='z', warp=.015, taper=(.85, .85))
for z, r in ((1.0, .03), (.58, -.035)): m.box((3.0, .09, .17), WOODL, (0, -.12, z), (0, r, 0), 'wood', .025, uv='x', warp=.02)
done(m, dist=.6)
lib.CUT = .3
m = Model('pole')
m.lathe([(.15, -.2), (.13, 1), (.11, 5.4), (.08, 5.45), (0, 5.45)], '#7a5136', cls='wood', seg=12, uv='z')
for z, w in ((4.95, 1.9), (4.45, 1.4)):
    m.box((.14, w, .15), '#8c5d3a', (.1, 0, z), cls='wood', uv='y', bevel=.02)
    for y in (-w * .42, -w * .2, w * .2, w * .42): m.lathe([(.05, 0), (.06, .03), (.035, .07), (.06, .1), (.05, .16), (0, .18)], '#58c9bb', (.1, y, z + .08), cls='glass', seg=10)
for s in (-1, 1): m.tube([(.1, 0, 4.0), (.1, s * .62, 4.88)], .03, IRON, 'iron', 6)
done(m, dist=.5)
m = Model('lamp')
m.lathe([(.2, 0), (.2, .08), (.1, .16), (.07, .3), (.055, 2.5), (.09, 2.55), (.05, 2.62)], '#3a3350', cls='iron', seg=16).tube([(0, 0, 2.55), (.1, 0, 2.95), (.4, 0, 3.05), (.62, 0, 2.9)], .035, '#3a3350', 'iron', 8)
m.lathe([(.22, 0), (.16, .1), (.05, .2), (0, .22)], '#3a3350', (.62, 0, 2.72), cls='iron', seg=16).ball(.14, '#ffd27a', (.62, 0, 2.66), cls='glow', seg=14).torus(.2, .02, BRASS, (.62, 0, 2.73), seg=20)
done(m, dist=.4)
m = Model('windTower')
for x in (-1, 1):
    for y in (-1, 1): m.box((.2, .2, 7.4), WOOD, (x * .72, y * .72, 3.6), (y * .115, -x * .115, 0), 'wood', .03, uv='z')
for z in (1.3, 3.3, 5.3):
    w = 1.1 - z * .115
    for s in (-1, 1): m.plank((w * 2 + .3, .1, .16), WOODL, (0, s * w, z)); m.plank((.1, w * 2 + .3, .16), WOODL, (s * w, 0, z)); m.plank((w * 2.6, .07, .12), WOODD, (0, s * (w - .1), z - 1), (0, s * .7, 0))
m.cyl(.95, .16, WOOD, (0, 0, 7.05), cls='wood', uv='x', seg=20).cyl(.16, 1.3, IRON, (0, -.1, 7.75), (math.pi / 2, 0, 0), 'iron').box((.05, 1.4, .75), '#c9322a', (0, 1.4, 7.75), bevel=.02).box((.24, .24, .7), IRON, (0, 0, 7.4), cls='iron')
done(m)
m = Model('windRotor')  # spins about y
for i in range(12): a = i * math.pi / 6; m.box((.46, .035, 1.35), '#c9322a' if i % 3 == 0 else '#f6e6c8', (math.sin(a) * 1.35, 0, math.cos(a) * 1.35), (0, a, 0), bevel=.012, taper=(1.35, 1)).box((.05, .05, 1.9), IRON, (math.sin(a) * 1.0, .05, math.cos(a) * 1.0), (0, a, 0), 'iron', .01)
m.torus(1.55, .03, IRON, (0, .05, 0), (math.pi / 2, 0, 0), 'iron').cyl(.24, .24, BRASS, (0, 0, 0), (math.pi / 2, 0, 0), 'metal'); R.append(m.build(dist=.4, strength=.5))
m = Model('waterTower')
for i in range(6): a = i * math.pi / 3; m.box((.2, .2, 3.4), WOOD, (math.cos(a) * 1.15, math.sin(a) * 1.15, 1.6), (-math.sin(a) * .06, math.cos(a) * .06, 0), 'wood', .03, uv='z'); m.plank((1.5, .08, .14), WOODL, (math.cos(a + .52) * 1.05, math.sin(a + .52) * 1.05, 1.6), (0, .7 * (-1) ** i, a + 2.1))
m.cyl(1.55, .2, WOODD, (0, 0, 3.35), cls='wood', uv='x', seg=24)
for i in range(22): a = i * 2 * math.pi / 22; m.plank((.40, .1, 2.0), '#a9683c', (math.cos(a) * 1.36, math.sin(a) * 1.36, 4.45), (0, 0, a + math.pi / 2))
for z in (3.75, 4.5, 5.2): m.torus(1.42, .035, IRON, (0, 0, z), cls='iron', seg=40)
m.lathe([(1.62, 0), (1.6, .05), (.1, .95), (.08, 1.05), (0, 1.1)], '#8a3a34', (0, 0, 5.42), seg=12).tube([(0, -1.3, 3.7), (0, -2.0, 3.6), (0, -2.5, 3.1)], .11, IRON, 'iron', 10)
done(m)
m = Model('barrels'); T.barrel(m, (0, 0, 0), .4, 1.0); T.barrel(m, (.85, .2, 0), .4, 1.0, '#b0703c'); T.barrel(m, (.2, -.95, .4), .4, 1.0, '#8f5a34', rot=(0, 1.57, .5)); done(m, dist=.7)
m = Model('crates'); T.crate(m, 1.0, (0, 0, 0), .15); T.crate(m, .8, (1.05, .15, 0), -.2, '#d89a55'); T.crate(m, .7, (.2, .05, 1.02), .5, '#cf9050'); done(m, dist=.7)
m = Model('hay')
for i, (x, y, z) in enumerate(((0, 0, .5), (1.15, .1, .5), (.55, .05, 1.38))):
    m.cyl(.52, 1.0, '#e8b23e', (x, y, z), (math.pi / 2, 0, .1), 'matte', bevel=.08, seg=24)
    for k in (-.25, .25): m.torus(.53, .022, '#a8701e', (x, y + k, z), (math.pi / 2, 0, .1), 'matte', 24, 6)
    for k in range(4): m.torus(.11 + k * .11, .014, '#c98f2a', (x + .05, y - .5, z), (math.pi / 2, 0, .1), 'matte', 20, 4)
    for k in range(26): a = k * 2.4; blade(m, (x + math.cos(a) * .5, y + random.uniform(-.45, .45), z + math.sin(a) * .5), a, .2, .012, .4, ('#d99a2e', '#ffe08a'), cls='matte', lift=.8, seg=2)
done(m, dist=.7)
m = Model('station')
for k in range(17): m.plank((.485, 2.9, .12), WOOD, (-4 + k * .5, 0, .62))
for y in (-1.38, 1.38): m.box((8.6, .16, .5), WOODD, (0, y, .3), cls='wood', uv='x', bevel=.03)
for x in (-3.9, -1.3, 1.3, 3.9): m.box((.3, .3, .6), '#8d7f86', (x, -1.2, .2), cls='rock', bevel=.05)
for x in (-3.25, 3.25):
    m.box((.3, .3, 4.9), '#7a4a2c', (x, .3, 2.9), (0, 0, 0), 'wood', .04, uv='z', warp=.01).box((.44, .44, .14), WOODL, (x, .3, 5.38), cls='wood', uv='x', bevel=.03)
    m.box((.42, .42, .5), WOODD, (x, .3, .9), cls='wood', uv='z', bevel=.04)
    m.tube([(x * .74, .3, 5.1), (x * .74, .3, 4.72)], .035, '#d8b878', 'matte', 7)
m.box((7.5, .3, .3), '#7a4a2c', (0, .3, 5.15), cls='wood', uv='x', bevel=.04, warp=.012)
m.box((6.3, .22, 1.95), '#5a2c1d', (0, .3, 3.75), cls='wood', uv='x', bevel=.05)
for z in (2.86, 4.64): m.box((6.5, .34, .2), WOODL, (0, .28, z), cls='wood', uv='x', bevel=.04)
for x in (-3.15, 3.15): m.box((.2, .34, 1.95), WOODL, (x * .985, .28, 3.75), cls='wood', uv='z', bevel=.04)
for x in (-2.98, 2.98):
    for z in (2.88, 4.62): m.ball(.06, BRASS, (x, .10, z), cls='metal', seg=10)
T.crate(m, .8, (-2.2, .55, .68), .2); T.barrel(m, (2.3, .6, .68), .3, .75)
done(m, dist=1.0)

print('TRIS', {r.name: sum(sum(len(p.vertices) - 2 for p in c.data.polygons) for c in r.children) for r in R})
gone = ('grassDry', 'grass', 'flowers', 'grassNight', 'fern', 'tree', 'bush', 'reeds', 'lily', 'pine')
R = [r for r in R if r.name not in gone]
pack(OUT, R)
if '--preview' in sys.argv:
    for r in R: r.location = (0, 0, -500)
    def scene(path, items, cam, tgt, size=(1280, 560), lens=45, bg='#9fd0ee'):
        for n, p, rz in items: o = bpy.data.objects[n]; o.location = p; o.rotation_euler.z = rz
        preview(path, tgt, cam, size, lens, bg=bg, samples=16)
        for n, p, rz in items: bpy.data.objects[n].location = (0, 0, -500)
    scene('/tmp/pv/p1.png', [('cliffSand', (-6, 8, 0), 0), ('spireSand', (1.5, 9, 0), 0), ('cactusA', (0, 0, 0), 0), ('cactusB', (2.4, -.6, 0), 0), ('agave', (-1.8, -1, 0), 0), ('grassDry', (-.9, -1.8, 0), 0), ('rockASand', (-4, .5, 0), 0), ('rockBSand', (4.8, 1, 0), 0), ('deadtree', (7.4, 1.5, 0), 0), ('pebblesSand', (1, -2, 0), 0), ('windTower', (11, 9, 0), 0), ('windRotor', (11, 8.2, 7.75), 0), ('waterTower', (6, 9, 0), 0)], (1, -14, 5), (2, 2, 2.4))
    scene('/tmp/pv/p2.png', [('houseA', (-6, 0, 0), 0), ('houseB', (0, 0, 0), 0), ('houseC', (5.6, 0, 0), 0), ('fence', (-1, -4.5, 0), 0), ('barrels', (3, -4, 0), 0), ('hay', (6, -4, 0), 0), ('lamp', (-4, -4.2, 0), 0), ('crates', (-6.8, -4, 0), 0)], (2, -17, 6), (0, 0, 2.6))
    scene('/tmp/pv/p3.png', [('tree', (-5, 3, 0), 0), ('bush', (-1.8, .5, 0), 0), ('reeds', (.2, 0, 0), 0), ('lily', (1.8, -1, .05), 0), ('fern', (3.4, 0, 0), 0), ('grass', (-.6, -1.2, 0), 0), ('flowers', (.6, -1.6, 0), 0), ('stump', (-3.6, -.6, 0), 0), ('cliffMoss', (3, 7, 0), 0), ('pine', (7.5, 3, 0), 0), ('crystal', (6, -.5, 0), 0), ('snowmound', (9, 0, 0), 0)], (1.5, -11, 4), (1.6, 1, 1.6))
    scene('/tmp/pv/p4.png', [('cabin', (-6, 3, 0), 0), ('portal', (0, 2, 0), 1.2), ('gold', (-1.5, -1.5, 0), 0), ('glowcrystal', (0.2, -1.6, 0), 0), ('minecart', (2.2, -1, 0), 0), ('rockBCave', (4.5, 0, 0), 0), ('spireCave', (7, 4, 0), 0), ('station', (3, 9, 0), 0), ('sleeper', (-3, -1.6, 0), 1.2)], (1, -13, 5), (0, 2, 2))
