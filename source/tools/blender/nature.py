"""Eroded cliffs, boulders, peaks, trees and ground cover."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import *

UV = {k: ((i % 4) / 4 + .002, 1 - (i // 4 + 1) / 3 + .002, (i % 4 + 1) / 4 - .002, 1 - (i // 4) / 3 - .002) for i, k in enumerate(('sprig', 'pine', 'pinesnow', 'fern', 'grass', 'grass2', 'dry', 'flowers', 'reeds', 'flowers2'))}
PAL = {  # cavity, body, body light, ledge, cap
    'Sand': ('#7c2f1f', '#c15a34', '#dd8450', '#efb27c', '#e9a670'),
    'Moss': ('#2f3026', '#5d5d49', '#7d7a5c', '#8d9350', '#6f973a'),
    'Snow': ('#454657', '#7d7b8f', '#a29cac', '#e6eefb', '#fbfdff'),
    'Cave': ('#23264d', '#4d538c', '#6a72ad', '#8d97d6', '#7680bd'),
}
R = []


def surface(m, V, nT, nZ, col, cls='rock'):
    """Closed ring grid, V is [nZ, nT, 3]; the last ring collapses into a cap."""
    P = V.reshape(-1, 3); F = []
    for j in range(nZ - 1):
        for i in range(nT):
            a, b = j * nT + i, j * nT + (i + 1) % nT; F.append([a, b, b + nT, a + nT])
    m.raw(P.tolist(), F, [tuple(c) for c in np.clip(col.reshape(-1, 3), 0, 1)], cls)


def grid_normals(V):
    du = np.roll(V, -1, 1) - np.roll(V, 1, 1); dv = np.empty_like(V); dv[1:-1] = V[2:] - V[:-2]; dv[0] = V[1] - V[0]; dv[-1] = V[-1] - V[-2]
    n = np.cross(du, dv); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)


def butte(m, at, R0, H, pal, seed, nT=96, nZ=44, talus=.55, flute=.20, taper=.12, strata=5, squash=(1, 1), cap=.0, lean=0):
    """Weathered tower: fluted walls, stepped strata, a skirt of fallen rock and a worn top."""
    k0, k1, k2, k3, k4 = [rgb(c) for c in PAL[pal]]; rs = np.random.RandomState(seed); th = np.linspace(0, 2 * np.pi, nT, endpoint=False)
    ts = np.concatenate([np.linspace(0, 1, nZ - 9) ** .92, np.ones(9)]); caps = np.concatenate([np.ones(nZ - 9), np.array([.975, .93, .85, .72, .56, .40, .25, .10, .0])])
    T, Z = np.meshgrid(th, ts); K = np.repeat(caps[:, None], nT, 1)
    cy = np.stack([np.cos(T) * 1.0 + seed * 3.7, np.sin(T) * 1.0 + seed, np.zeros_like(T)], -1)
    sh = 1 + (noise3(cy * [1, 1, 0] + 5, 1.1) - .5) * .75  # outline of the plan
    fl = lambda f, z: 1 - ab2(noise3(cy + np.stack([0 * T, 0 * T, Z * z], -1), f) * 2 - 1)
    ridged = fl(2.7, .22) * .6 + fl(6.1, .35) * .28 + fl(13., .8) * .12
    st = Z * strata + (noise3(cy, 1.4) - .5) * 1.1 + rs.rand(); fr = st - np.floor(st); step = ss(.0, .13, fr) * (1 - ss(.80, 1., fr)); hard = np.array(rs.rand(40))[np.floor(st).astype(int) % 40]
    r = R0 * sh * (1 - taper * Z) * (1 - flute * ridged * (.55 + .6 * hard)) + R0 * .075 * (step * (.4 + hard) - .5)
    tz = np.clip(1 - Z / .34, 0, 1); lump = noise3(cy * 1. + np.stack([0 * T, 0 * T, Z * 5], -1), 5.2); r = r + R0 * talus * tz ** 1.7 * (.75 + .6 * lump)
    r = r * K; z = Z * H * (1 - .10 * (noise3(cy, 1.7) - .3) * ss(.6, 1, Z)) + (1 - K) * H * cap + (K < .99) * (noise3(np.stack([r * np.cos(T) + seed, r * np.sin(T), 0 * T], -1), .9 / max(.5, R0 * .4)) - .4) * H * .05
    V = np.stack([np.cos(T) * r * squash[0] + lean * Z * H, np.sin(T) * r * squash[1], z - .35], -1); N = grid_normals(V); up = np.clip(N[..., 2], 0, 1)
    band = noise3(np.stack([Z * 0, Z * 0, np.floor(st) * .77 + seed], -1), 1.)[..., None]; c = k1 + (k2 - k1) * np.clip(band * 1.6 - .3, 0, 1)
    c = c + (k0 - c) * (ss(.42, .92, ridged) * .72 * (1 - tz))[..., None]; c = c + (k3 - c) * (ss(.35, .75, up) * .75)[..., None]
    c = c + (k0 - c) * (ss(.90, .99, fr) * .35 * (K > .99))[..., None]  # shadow line under each ledge
    n2 = noise3(V * 1. + 3, 1.3); capw = ss(.45, .80, up + (n2 - .5) * .35) * (ss(.55, .8, Z) if pal == 'Sand' else ss(.05, .25, Z) if pal == 'Moss' else 1)
    c = c + (k4 - c) * capw[..., None]; c = c * (.86 + .26 * noise3(V, 2.7))[..., None]
    if pal != 'Sand': c = c + (rgb({'Moss': '#56762f', 'Snow': '#dbe7f7', 'Cave': '#5d669f'}[pal]) - c) * (tz * .45 * ss(.3, .7, up))[..., None]
    V = V + np.array([at[0], at[1], at[2] if len(at) > 2 else 0]); surface(m, V, nT, nZ, c); return V


ab2 = np.abs


def peak(m, at, R0, H, pal, seed, nT=110, nZ=34, snow=.35):
    """Mountain with branching ridges; snow settles where the slope lets it."""
    k0, k1, k2, k3, k4 = [rgb(c) for c in PAL[pal]]; th = np.linspace(0, 2 * np.pi, nT, endpoint=False); q = np.linspace(1, 0, nZ); T, Q = np.meshgrid(th, q)
    x, y = np.cos(T) * Q, np.sin(T) * Q; P = np.stack([x * 1.6 + seed * 2.3, y * 1.6 + seed, 0 * x], -1)
    rd = lambda f: 1 - ab2(noise3(P + (noise3(P + 5, 2.0)[..., None] - .5) * .30, f) * 2 - 1); rr = rd(1.6) * .55 + rd(3.7) * .28 + rd(8.2) * .17
    h = (1 - Q) ** 1.12 * (.62 + .55 * rr) + (rr - .5) * .20 * ss(0, .35, 1 - Q) * Q; h = np.maximum(h, 0) - .04
    V = np.stack([x * R0 * (1 + .2 * (noise3(P, 1.1) - .5)), y * R0, h * H], -1); N = grid_normals(V); up = np.clip(N[..., 2], 0, 1); n = noise3(V, 1.1 / max(1, R0 * .12))
    c = k1 + (k2 - k1) * n[..., None]; c = c + (k0 - c) * (ss(.55, .25, rr) * .7)[..., None]; s = ss(.40, .62, up + (h - snow) * .55 + (n - .5) * .35); c = c + (k4 - c) * s[..., None]
    surface(m, V + np.array([at[0], at[1], at[2] if len(at) > 2 else 0]), nT, nZ, c)


def boulder(m, size, pal, p=(0, 0, 0), seed=0, sub=4, tris=1500, sink=.22):
    """Chiselled stone: random planes joined with soft edges, then chipped."""
    rs = np.random.RandomState(seed); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); D = np.array([v.co[:] for v in b.verts], 'f'); F = [[v.index for v in f.verts] for f in b.faces]; b.free()
    n = rs.randn(17, 3); n /= np.linalg.norm(n, axis=1, keepdims=True); d = rs.uniform(.70, 1.0, 17); q = np.clip(D @ n.T, .05, None) / d; r = 1 / (np.sum(q ** 38, 1) ** (1 / 38)); r = np.minimum(r, 1.25)
    V = D * r[:, None]; V = V * (1 + (noise3(V + seed, 3.2) - .5) * .10 + (noise3(V + seed, 8.5) - .5) * .045)[:, None] * np.array(size); V[:, 2] = np.maximum(V[:, 2], -size[2] * .45)
    me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], F); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); dm = ob.modifiers.new('d', 'DECIMATE'); dm.ratio = min(1, tris / len(F)); ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
    V = np.array([v.co[:] for v in m2.vertices], 'f'); N = np.array([v.normal[:] for v in m2.vertices], 'f'); F = [list(x.vertices) for x in m2.polygons]; curv = np.zeros(len(V)); cnt = np.zeros(len(V)) + 1e-6
    for e in m2.edges: a, c = e.vertices; k = (V[a] - V[c]) @ (N[a] - N[c]) / (np.sum((V[a] - V[c]) ** 2) ** .5 + 1e-6); curv[a] += k; curv[c] += k; cnt[a] += 1; cnt[c] += 1
    curv /= cnt; ev.to_mesh_clear(); bpy.data.objects.remove(ob); k0, k1, k2, k3, k4 = [rgb(c) for c in PAL[pal]]; up = np.clip(N[:, 2], 0, 1); nn = noise3(V, 2.6)
    c = k1 + (k2 - k1) * nn[:, None]; c = lerp(c, k3, np.clip(curv * 1.5, 0, 1) * .75); c = lerp(c, k0, np.clip(-curv * 1.5, 0, 1) * .6); c = lerp(c, k4, ss(.55, .85, up + (nn - .5) * .4) * (.45 if pal == 'Sand' else .95 if pal != 'Cave' else .3)); c = lerp(c, k0, ss(.1, -.5, V[:, 2] / size[2]) * .45)
    m.raw((V + np.array(p) + [0, 0, size[2] * (.45 - sink)]).tolist(), F, [tuple(x) for x in np.clip(c, 0, 1)], 'rock')


def done(m, ground=True, dec=1., **k):
    r = m.build(ground=ground, **{'dist': 1.4, 'samples': 14, 'strength': .8, **k}); R.append(r)
    if dec < 1:  # bake on the dense mesh, then keep only the triangles that matter
        for o in r.children:
            if '__rock' in o.name:
                bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = dec; bpy.ops.object.modifier_apply(modifier='d')


def stones():
    for pi, pal in enumerate(PAL):
        s = pi * 50
        m = Model('rockA' + pal); boulder(m, (1.15, .9, .85), pal, (0, 0, 0), s + 1); done(m)
        m = Model('rockB' + pal); boulder(m, (.95, .8, 1.2), pal, (0, 0, 0), s + 2); boulder(m, (.6, .55, .5), pal, (1.05, .4, 0), s + 3, 3, 700); boulder(m, (.36, .32, .3), pal, (-.9, .55, 0), s + 4, 3, 320); boulder(m, (.22, .25, .18), pal, (.55, -.85, 0), s + 5, 2, 200); done(m)
        m = Model('pebbles' + pal)
        for i in range(8): q = random.uniform(.06, .19); a = i * 2.4; boulder(m, (q, q * .85, q * .7), pal, (math.cos(a) * .2 * i ** .7, math.sin(a) * .2 * i ** .7, 0), s + 10 + i, 2, 90)
        done(m, dist=.4)
        m = Model('cliff' + pal)
        if pal == 'Snow':
            for i, (x, y, r, h) in enumerate(((0, .6, 2.5, 4.4), (2.6, .2, 1.7, 2.7), (-2.6, .1, 1.9, 3.3), (.9, -1.3, 1.3, 1.5), (-4.1, -.5, 1.0, 1.3))): butte(m, (x, y), r, h, pal, s + 20 + i, 84, 36, .35, .26, .24, 4)
        elif pal == 'Cave':
            for i, (x, y, r, h) in enumerate(((0, .4, 2.0, 5.2), (2.1, .1, 1.5, 3.6), (-2.2, .3, 1.6, 4.2), (.8, -1.4, 1.0, 1.9), (-1.2, -1.2, .9, 1.4), (3.6, -.3, .9, 1.7))): butte(m, (x, y), r, h, pal, s + 20 + i, 76, 34, .30, .34, .34, 3, cap=.06)
        else:
            for i, (x, y, r, h) in enumerate(((0, .5, 2.7, 4.0), (2.8, .1, 1.9, 2.6), (-2.8, .2, 2.1, 3.1), (.6, -1.5, 1.6, 1.3), (-4.4, -.4, 1.1, 1.1))): butte(m, (x, y), r, h, pal, s + 20 + i, 88, 38, .42, .20 if pal == 'Sand' else .26, .10 if pal == 'Sand' else .18, 5)
        done(m, dist=2.2, dec=.36)
        m = Model('spire' + pal)
        if pal == 'Sand': butte(m, (0, 0), 1.55, 6.8, pal, s + 31, 88, 54, 1.0, .24, .10, 8); butte(m, (1.9, .5), .95, 3.6, pal, s + 32, 64, 36, .8, .24, .15, 5)
        elif pal == 'Cave': butte(m, (0, 0), 1.45, 7.2, pal, s + 31, 80, 50, .55, .38, .62, 4, cap=.05); butte(m, (1.5, .5), .9, 4.4, pal, s + 32, 60, 34, .5, .38, .66, 3, cap=.05); butte(m, (-1.4, .1), .8, 3.0, pal, s + 33, 60, 30, .5, .38, .66, 3, cap=.05)
        else: butte(m, (0, 0), 1.6, 6.2, pal, s + 31, 84, 46, .5, .28, .22, 6); butte(m, (-1.7, .4), 1.0, 3.4, pal, s + 32, 64, 32, .5, .28, .2, 4)
        done(m, dist=2, dec=.32)
        for v in (0, 1):  # distant ranges
            m = Model('range' + pal + 'AB'[v]); rs = random.Random(s + 90 + v)
            if pal == 'Snow':
                for i in range(6): x = -15 + i * 6 + rs.uniform(-1.5, 1.5); peak(m, (x, rs.uniform(-3, 3), -1), rs.uniform(6.5, 10), rs.uniform(9, 17), pal, s + 60 + i + v * 9)
            elif pal == 'Moss':
                for i in range(7): x = -15 + i * 5 + rs.uniform(-1, 1); butte(m, (x, rs.uniform(-2.5, 2.5), -1), rs.uniform(2.4, 4.0), rs.uniform(6, 13), pal, s + 60 + i + v * 9, 80, 36, .5, .26, .28, 5, cap=.06)
            elif pal == 'Cave':
                for i in range(9): x = -16 + i * 4 + rs.uniform(-1, 1); butte(m, (x, rs.uniform(-2.5, 2.5), -1), rs.uniform(2.0, 3.6), rs.uniform(8, 17), pal, s + 60 + i + v * 9, 72, 36, .4, .36, .60, 4, cap=.05)
            else:
                for i, (x, w, h) in enumerate(((-12, 5.6, 9.5), (-2.5, 2.0, 12.5), (3.0, 1.5, 10), (12, 6.4, 8.2)) if v == 0 else ((-13, 2.2, 11), (-5, 6.6, 7.4), (6.5, 2.6, 13), (13.5, 3.8, 9))): butte(m, (x + rs.uniform(-1, 1), rs.uniform(-2, 2), -1), w, h, pal, s + 60 + i + v * 9, 128, 52, .85, .17, .07, 7, squash=(1, .8))
            done(m, dist=4, dec=.27)


# ------------------------------------------------------------------- plants
def card(m, base, direction, up, w, h, tile, c0, c1, center=None, bend=.0, flip=False):
    """One leaf sheet from `base` growing along `direction`, facing roughly `up`."""
    d = Vector(direction).normalized(); s = d.cross(Vector(up)); s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0)); n = s.cross(d); b = Vector(base)
    u0, v0, u1, v1 = UV[tile]
    if flip: u0, u1 = u1, u0
    p = [b - s * w / 2, b + s * w / 2, b + s * w / 2 + d * h + n * bend, b - s * w / 2 + d * h + n * bend]
    nn = [(x - Vector(center)).normalized() if center is not None else (n if n.z > 0 else -n) for x in p]
    m.card([x[:] for x in p], (u0, v0, u1, v1), nn, [c0, c0, c1, c1])


def limb(m, p, d, L, r, depth, c, tips, rnd, droop=.0):
    d = Vector(d).normalized(); pts, rr = [Vector(p)], [r]
    for i in range(5): d = (d + Vector([rnd.uniform(-.20, .20) for _ in range(3)]) + Vector((0, 0, .10 - droop))).normalized(); pts.append(pts[-1] + d * L / 5); rr.append(r * (1 - .145 * (i + 1)))
    m.tube(pts, rr, c, 'wood', 10 if depth > 1 else 6, 'z')
    if depth: 
        for i in range(3 + (depth > 1)): a = rnd.random() * 6.3 + i * 2.1; limb(m, pts[2 + i % 4], d * .55 + Vector((math.cos(a), math.sin(a), .35)), L * .62, rr[3] * .72, depth - 1, c, tips, rnd, droop)
    if depth < 2: tips.append((pts[-1], d))


def tree(name, seed, h=2.6, spread=1.0, n=680, cols=('#c4d29a', '#fbffdf')):
    m = Model(name); rnd = random.Random(seed); tips = []
    for i in range(6): a = i * 1.05 + rnd.random() * .4; m.tube([(0, 0, .5), (math.cos(a) * .34, math.sin(a) * .34, .16), (math.cos(a) * .85, math.sin(a) * .85, -.12)], [.20, .13, .03], '#5f4632', 'wood', 8, 'z')
    m.tube([(0, 0, -.1), (.03, .02, h * .35), (-.05, .05, h * .7), (.04, 0, h)], [.33, .23, .19, .15], '#6b5038', 'wood', 14, 'z')
    for i in range(5): a = i * 1.257 + rnd.random() * .5; limb(m, (.0, 0, h * (.62 + .09 * i)), (math.cos(a) * spread, math.sin(a) * spread, .75), 1.35, .115, 1, '#6b5038', tips, rnd)
    limb(m, (.04, 0, h * .97), (0, 0, 1), 1.3, .13, 1, '#6b5038', tips, rnd); blobs = [(t + d * .12, rnd.uniform(.60, .86)) for t, d in tips]; blobs += [((blobs[i][0] + blobs[(i * 3 + 5) % len(blobs)][0]) / 2 + Vector((0, 0, .25)), .8) for i in range(8)]; mid = sum((b[0] for b in blobs), Vector()) / len(blobs); blobs += [(mid + Vector((math.cos(i * 2.4) * 1.45 * math.sqrt(1 - q * q), math.sin(i * 2.4) * 1.45 * math.sqrt(1 - q * q), q * 1.05)), .72) for i, q in ((i, 1 - 1.6 * (i + .5) / 16) for i in range(16))]; C0 = sum((b[0] for b in blobs), Vector()) / len(blobs); zlo = min(b[0].z for b in blobs) - .6; zhi = max(b[0].z for b in blobs) + .8
    for i in range(n):
        c, r = blobs[i % len(blobs)]; z = 1 - 2 * ((i * .618) % 1); a = i * 2.399963; q = math.sqrt(max(0, 1 - z * z)); o = Vector((math.cos(a) * q, math.sin(a) * q, z * .8)); p = c + o * r * rnd.uniform(.45, .95); out = (p - C0); g = max(0, min(1, (p.z - zlo) / (zhi - zlo))); k = (.62 + .50 * g) * (.66 + .42 * min(1, out.length / 1.7)) * rnd.uniform(.85, 1.12)
        c0, c1 = tint(cols[0], k * .85), tint(cols[1], k); s = rnd.uniform(.52, .76); nc = C0 + (c - C0) * .35 - Vector((0, 0, .5)); dr = (o + Vector((0, 0, -.35)) + Vector([rnd.uniform(-.35, .35) for _ in range(3)])).normalized(); card(m, p - dr * s * .3, dr, o + Vector((0, 0, .6)), s, s, 'sprig', c0, c1, nc, -.12, rnd.random() < .5)
    done(m, dist=1.4)


def pinetree(name, seed, H=4.6, snow=True):
    m = Model(name); rnd = random.Random(seed); m.tube([(0, 0, -.1), (.02, 0, H * .3), (-.02, .02, H * .7), (0, 0, H * .98)], [.23, .16, .09, .02], '#6a4a36', 'wood', 10, 'z'); lv = 21
    for l in range(lv):
        t = l / (lv - 1); z = .55 + t * (H - .75); L = (1.60 * (1 - t) ** .80 + .26) * rnd.uniform(.92, 1.06); n = int(9 - t * 3.4)
        for i in range(n):
            a = 2 * math.pi * (i + (l % 2) * .5) / n + rnd.uniform(-.18, .18); dz = -.42 + t * 1.0 + rnd.uniform(-.1, .1); d = Vector((math.cos(a), math.sin(a), dz)); k = (.62 + .45 * t) * rnd.uniform(.88, 1.1); l_ = L * rnd.uniform(.88, 1.1)
            card(m, (math.cos(a) * .03, math.sin(a) * .03, z), d, (0, 0, 1), l_ * 1.12, l_, 'pinesnow' if snow and rnd.random() < .62 else 'pine', tint('#a8bdb8' if snow else '#a9b795', k * .55), tint('#ffffff', k), (0, 0, z - l_ * .9), -.10 * l_)
            card(m, (0, 0, z - .06), d + Vector((0, 0, -.10)), (-math.sin(a), math.cos(a), .15), l_ * .80, l_ * .96, 'pine', tint('#9cada3', k * .55), tint('#d5e2da', k * .95), (0, 0, z - l_ * .8), 0)
            if t < .8: card(m, (math.cos(a) * .02, math.sin(a) * .02, z - .10), d + Vector((0, 0, -.28)), (0, 0, 1), l_ * .95, l_ * .85, 'pine', tint('#8a9a92', k * .4), tint('#b9c9c0', k * .75), (0, 0, z - l_ * .6), -.10 * l_)
    card(m, (0, 0, H - .55), (0, 0, 1), (0, 1, 0), .55, .8, 'pine', '#c9d9d0', '#ffffff', (0, 0, H - 1)); card(m, (0, 0, H - .55), (0, 0, 1), (1, 0, 0), .55, .8, 'pine', '#c9d9d0', '#ffffff', (0, 0, H - 1)); done(m, dist=1.2)


def tuft(name, tile, n, w, h, r, c0, c1, tile2=None, lean=.35):
    m = Model(name); rnd = random.Random(name)
    for i in range(n):
        a = i * math.pi / n * 1.0 + rnd.uniform(-.2, .2); q = r * math.sqrt(i / n); b = i * 2.4; k = rnd.uniform(.85, 1.12); o = Vector((math.cos(b) * q, math.sin(b) * q, -.03)); f = Vector((-math.sin(a), math.cos(a), 0)) * lean * rnd.choice((-1, 1)); s = rnd.uniform(.82, 1.15)
        card(m, o, Vector((f.x, f.y, 1)), Vector((-math.sin(a), math.cos(a), .02)), w * s, h * s, tile2 if tile2 and i % 3 == 2 else tile, tint(c0, k), tint(c1, k), o + Vector((0, 0, -1.2)), 0, rnd.random() < .5)
    R.append(m.build(ao=False))


def plants():
    tree('tree', 3); tree('tree2', 11, 3.3, 1.15, 600, ('#b9c98c', '#f2ffc4')); pinetree('pine', 2); pinetree('pine2', 9, 5.6); pinetree('pineGreen', 5, 4.8, False)
    m = Model('bush'); rnd = random.Random(6)
    for i in range(62):
        z = 1 - 1.25 * ((i * .618) % 1); a = i * 2.4; q = math.sqrt(max(0, 1 - z * z)); o = Vector((math.cos(a) * q, math.sin(a) * q, max(0, z))); c = Vector((((i % 3) - 1) * .42, ((i * 7) % 3 - 1) * .16, .12)); p = c + o * .36; k = (.50 + .55 * max(0, z)) * rnd.uniform(.85, 1.1); s = rnd.uniform(.46, .66); d = o + Vector((0, 0, .15)); card(m, p - d * .12, d, o + Vector((0, 0, .8)), s, s, 'sprig', tint('#b4c48c', k * .7), tint('#f4ffd2', k), (0, 0, -.6), -.06, rnd.random() < .5)
    R.append(m.build(ao=False))
    m = Model('fern'); rnd = random.Random(2)
    for i in range(11): a = i * 2.4; l = rnd.uniform(.75, 1.05); d = Vector((math.cos(a), math.sin(a), .75 - (i % 3) * .22)); card(m, (0, 0, 0), d, (0, 0, 1), l * .62, l, 'fern', tint('#9fb27c', .7), '#efffcf', (0, 0, -.8), -.24)
    R.append(m.build(ao=False))
    tuft('grass', 'grass', 5, .72, .62, .16, '#8d9a62', '#f6ffd2', 'grass2'); tuft('grassLow', 'grass2', 4, .80, .42, .2, '#8d9a62', '#eefac4', 'grass'); tuft('grassDry', 'dry', 5, .74, .66, .15, '#b08a62', '#fff2d8'); tuft('flowers', 'flowers', 3, .70, .62, .10, '#a9b48a', '#ffffff'); tuft('poppies', 'flowers2', 3, .62, .60, .10, '#b8a88a', '#ffffff', 'dry'); tuft('reeds', 'reeds', 4, 1.15, 1.75, .22, '#8a976a', '#fffbe4', None, .12); tuft('grassNight', 'dry', 5, .70, .58, .15, '#5c5f96', '#a9a6da')
    # lily pads keep real geometry, close to the water you see their edges
    m = Model('lily'); rnd = random.Random(8)
    for i, (x, y, r) in enumerate(((0, 0, .42), (.74, .22, .31), (-.52, .52, .27), (.2, -.70, .34), (-.62, -.30, .20))):
        k = 26; a0 = rnd.random() * 6; V = [(x, y, .02)]; Cc = [srgb('#c9dc7a')]; F = []
        for q, zz, c in ((.55, .022, '#6cab45'), (.94, .030, '#4a8f3a'), (1.0, .055, '#a8c95a')):
            for j in range(k + 1): a = a0 + j * 5.85 / k; V.append((x + math.cos(a) * r * q, y + math.sin(a) * r * q, zz + .006 * math.sin(j * 1.9))); Cc.append(tint(c, 1 + .16 * math.cos(a * 11)))
        for j in range(k):
            F.append([0, 1 + j, 2 + j])
            for q in range(2): o = 1 + q * (k + 1) + j; n = o + k + 1; F.append([o, n, n + 1, o + 1])
        m.raw(V, F, Cc, 'leaf')
    from foliage_tex import leaf
    for ring, (n, L, w, z) in enumerate(((9, .25, .062, .03), (8, .21, .055, .07), (6, .15, .045, .11))):
        for i in range(n):
            a = 2 * math.pi * (i + ring * .5) / n; d = Vector((math.cos(a), math.sin(a), .35 + ring * .5)).normalized(); s = Vector((-d.y, d.x, 0)).normalized(); V, F, Cc = [], [], []
            for k in range(6):
                t = k / 5; ww = w * math.sin(math.pi * t ** .7) ** .8 + .002; p = Vector((0, .02, z)) + d * L * t + Vector((0, 0, .06 * t * t))
                V += [(p - s * ww + Vector((0, 0, ww * .5)))[:], p[:], (p + s * ww + Vector((0, 0, ww * .5)))[:]]; c = mix('#ff7fb0', '#fff4f8', t * .8 + ring * .1); Cc += [c, tint(c, .9), c]
            for k in range(5): o = k * 3; F += [[o, o + 1, o + 4, o + 3], [o + 1, o + 2, o + 5, o + 4]]
            m.raw(V, F, Cc, 'leaf')
    m.ball(.045, '#ffc83a', (0, .02, .15), s=(1, 1, .7), cls='matte', seg=12); R.append(m.build(ao=False))


def build(): stones(); plants(); return R


if __name__ == '__main__':
    import time; reset(); random.seed(3); t = time.time(); build(); print('built', round(time.time() - t), {r.name: sum(sum(len(p.vertices) - 2 for p in c.data.polygons) for c in r.children) for r in R})
    pack(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/nature.bin'), R)
    if '--preview' in sys.argv:
        for r in R: r.location = (0, 0, -500)
        def scene(path, items, cam, tgt, lens=45):
            for n, p, s in items: o = bpy.data.objects[n]; o.location = p; o.scale = [s] * 3
            preview(path, tgt, cam, (1400, 600), lens, samples=24)
            for n, p, s in items: bpy.data.objects[n].location = (0, 0, -500); bpy.data.objects[n].scale = (1, 1, 1)
        scene('/tmp/pv/n1.png', [('rangeSandA', (-8, 45, 0), 1.3), ('rangeSandB', (30, 50, 0), 1.3), ('cliffSand', (-6, 10, 0), 1.2), ('spireSand', (6, 12, 0), 1.1), ('rockASand', (-3, 1, 0), 1), ('rockBSand', (4, 2, 0), 1), ('grassDry', (0, -1, 0), 1), ('grassDry', (1, 0, 0), 1), ('pebblesSand', (2, -1, 0), 1), ('poppies', (-1.4, -1, 0), 1)], (0, -14, 3.4), (1, 6, 3.2))
        scene('/tmp/pv/n2.png', [('rangeMossA', (0, 40, 0), 1.2), ('tree', (-5, 3, 0), 1), ('tree2', (1, 5, 0), 1), ('bush', (-2, 0, 0), 1), ('fern', (0, -1, 0), 1), ('grass', (1, -1.4, 0), 1), ('flowers', (1.8, -1.6, 0), 1), ('reeds', (3, 0, 0), 1), ('lily', (4.6, -1, 0), 1), ('cliffMoss', (9, 9, 0), 1.2), ('rockAMoss', (6, 1, 0), 1)], (1, -12, 3.6), (1.4, 3, 2.6))
        scene('/tmp/pv/n3.png', [('rangeSnowA', (-14, 50, 0), 1.3), ('rangeSnowB', (24, 54, 0), 1.3), ('pine', (-5, 3, 0), 1), ('pine2', (-1, 5, 0), 1), ('pineGreen', (3, 3, 0), 1), ('cliffSnow', (9, 9, 0), 1.2), ('rockBSnow', (5.5, 0, 0), 1), ('spireCave', (15, 10, 0), 1), ('rockACave', (9, 0, 0), 1)], (2, -13, 4), (2.6, 4, 3.4))
