import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import *

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/')
BRASS = '#f2a51c'
R = []
if '--still' not in sys.argv and '--preview' not in sys.argv: set_quality(.5)  # lighter meshes for the page, full detail for renders
import sculpt
Q_ = .62 if sculpt.QUALITY < 1 else 1
ab = np.abs


# ------------------------------------------------------------------ toon parts
# Eyes live in their own squashed space: a unit ball, an iris that slides over it to look
# around, an upper and a lower lid. The page moves every one of them.
EYE = dict(fox=((.200, .108, .335), (.066, .086, .112), .30), raccoon=((.196, .110, .325), (.066, .086, .108), .30), rabbit=((.180, .112, .345), (.066, .090, .120), .34), beaver=((.196, .108, .345), (.066, .080, .102), .30))
BROW = dict(fox=(.262, .112, .478), raccoon=(.258, .114, .464), rabbit=(.232, .118, .492), beaver=(.262, .110, .474))
EARS = dict(fox=(-.03, .165, .485), raccoon=(-.03, .215, .455), rabbit=(-.04, .095, .52), beaver=(-.04, .245, .43))


def eye_parts(name, iris, iris2, skin, lash):
    def ball(rad, th0, col, cls, m, rings=10, seg=int(40 * Q_)):
        """Part of a sphere around +x, th0 is the opening angle"""
        b = bmesh.new(); rows = [[b.verts.new((rad, 0, 0))]]
        for i in range(1, rings + 1):
            t = th0 * i / rings; rows.append([b.verts.new((rad * math.cos(t), rad * math.sin(t) * math.cos(2 * math.pi * k / seg), rad * math.sin(t) * math.sin(2 * math.pi * k / seg))) for k in range(seg)])
        for i in range(rings):
            for k in range(seg):
                q = [rows[i][0], rows[1][k], rows[1][(k + 1) % seg]] if i == 0 else [rows[i][k], rows[i + 1][k], rows[i + 1][(k + 1) % seg], rows[i][(k + 1) % seg]]
                b.faces.new(q)
        for f in b.faces: f.smooth = True
        b.normal_update(); m.add(b, cls, col)
    m = Model(name + '_eye'); ball(1., 2.0, '#fffdf8', 'eye', m, 14); R.append(m.build(ao=False))
    a, c = rgb(iris), rgb(iris2); m = Model(name + '_iris')
    def col(co, n):
        t = math.acos(max(-1, min(1, co.x / co.length))); up = co.z / co.length
        if t < .47: return (.012, .008, .014)
        q = (t - .47) / .29; x = lerp(a, c, np.array(np.clip(.55 + up * 1.1, 0, 1))) * (.86 + .22 * math.sin(math.atan2(co.z, co.y) * 14) * (1 - q))
        return tuple(np.clip(x * (1 if q < .80 else .42), 0, 1))
    ball(1.022, .76, col, 'eye', m, 16)
    for y, z, r in ((.20, .36, .19), (-.24, -.28, .095)):  # catchlights, the big one is what makes it look alive
        d = Vector((1, y, z)).normalized(); m.ball(r, '#ffffff', d * .990, (0, 0, 0), (.28, 1, 1), 'glow', 14)
    R.append(m.build(ao=False))
    for k, sg in (('lid', 1), ('lidb', -1)):
        m = Model(f'{name}_{k}'); b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=30, v_segments=18, radius=1.10)
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, 0), plane_no=(0, 0, sg), clear_inner=True)
        for f in b.faces: f.smooth = True
        b.normal_update(); m.add(b, 'cloth', skin)
        if sg > 0: m.tube([(math.cos(t) * 1.10, math.sin(t) * 1.10, 0) for t in np.linspace(-1.35, 1.35, 26)], [.014 + .045 * math.cos(t * 1.1) for t in np.linspace(-1.35, 1.35, 26)], lash, 'cloth', 8)
        R.append(m.build(ao=False))


def brow(name, col, thick=.021):
    m = Model('x'); put(m, carve([C((.004, -.052, -.012), (.012, 0, .014), thick * .8, thick, .02), C((.012, 0, .014), (.0, .056, -.012), thick, thick * .6, .02)], .007, 500, weave(col)), 'cloth'); finish(name, brow=m)


def smile(z0, w, h, a):
    """Laughing mouth seen from the front: flat top with raised corners, round below"""
    def f(P):
        y, z = P[..., 1], P[..., 2]; q = np.clip(ab(y) / w, 0, 1.2) ** 2; top = z0 + a * q; bot = z0 + a * q - h * (1 - q)
        return np.maximum.reduce([z - top, bot - z, ab(y) - w, .10 - P[..., 0]])
    return f


def toonhead(name, prims, paint, fur, mouth, nose, extras, teeth='band', tris=17000):
    m = Model(f'{name}_head'); P = list(prims); z0, w, h, a, tx = mouth; sm = smile(z0, w, h, a)
    keep = lambda V: -np.maximum(sm(V), -(solid(P, V) + .055))
    put(m, carve(P, .0105, tris, paint, fur, clip=keep, smooth=1), 'fur')
    deep = lambda V: lerp(rgb('#5a1420'), rgb('#8a2430'), ss(z0, z0 - h, V[:, 2]))
    put(m, carve(P, .009, 900, deep, offset=-.040, clip=lambda V: sm(V) - .014), 'cloth')
    put(m, carve([E((tx - .046, 0, z0 - h * .86), (.050, w * .60, h * .40), .02)], .007, 500, lambda V: rgb('#f0727e') * (.9 + .15 * noise3(V, 20))[:, None], clip=lambda V: sm(V) + .003), 'eye')
    if teeth == 'band': put(m, carve(P, .0075, 700, '#fffdf5', offset=-.013, clip=lambda V: np.maximum.reduce([sm(V) + .002, (z0 + a * np.clip(ab(V[..., 1]) / w, 0, 1) ** 2) - h * .30 - V[..., 2]])), 'eye')
    else:
        tw, tl = teeth
        for s in (1, -1): m.box((.022, tw, tl), '#fffdf5', (tx - .012, s * (tw * .5 + .0015), z0 - tl * .42), (0, .10, 0), 'eye', .010, 4)
    n, nc = nose; put(m, carve(n, .007, 1300, nc), 'eye'); extras(m); return m


def finish(name, **kw):
    for k, m in kw.items(): m.name = f'{name}_{k}'; R.append(m.build(dist=.30, strength=.50, samples=28))


def ear_mesh(outer, inner, back, front, tipc=None, tris=1500, fl=.4):
    def paint(V):
        d = solid(inner, V); c = lerp(rgb(back), rgb(front), ss(.022, -.004, d))
        if tipc: c = lerp(c, rgb(tipc[0]), ss(tipc[1] - .03, tipc[1] + .03, V[:, 2] + (noise3(V, 20) - .5) * .04))
        return c
    m = Model('ear'); put(m, carve(outer + [cut(q) for q in inner], .010, tris, paint, lambda V: fl * ss(-.01, .02, solid(inner, V)) + .05), 'fur'); return m


def hardpart(fn):
    m = Model('x'); fn(m); return m


def near(V, a, b): a, b = np.array(a), np.array(b); t = np.clip(((V - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(V - (a + t[:, None] * (b - a)), axis=1)
def around(V, name, k=1.): c, s, _ = EYE[name]; return np.minimum(*[np.sqrt((((V[:, 1] - q * c[1]) / s[1]) ** 2 + ((V[:, 2] - c[2]) / s[2]) ** 2)) for q in (1, -1)]) - k  # 0 on the outline of the eye
def blush(V, c, at=(.135, .235, .175), r=.075, col='#ff8f86', k=.55): return lerp(c, rgb(col), ss(r, r * .25, np.linalg.norm((V * [1, 1, 1]) - 0 - np.stack([np.full(len(V), at[0]), np.sign(V[:, 1]) * at[1], np.full(len(V), at[2])], 1), axis=1)) * k)


# ------------------------------------------------------------------ cloth
def folds(P, k=.007, f=11): return (noise3(P * [1, 1, 2.6], f) - .5) * 2 * k + (noise3(P + 3, 5) - .5) * k
def weave(c, c2=None, s=.0):
    c = rgb(c)
    def fn(V):
        n = noise3(V, 60)[:, None] * .10 + noise3(V + 9, 9)[:, None] * .14 + .88
        return c * n
    return fn


def checks(c1, c2=None, f=0): return weave(c1)


# The body is modelled with arms straight out and legs straight down. SKEL holds the joints,
# bone_weights() says which joint moves which point; the page (crew.js) uses the same numbers.
SKEL = dict(hips=(0, 0, -.80), spine=(0, 0, -.62), chest=(0, 0, -.36), shoulder=(0, .205, -.11), elbow=(0, .42, -.11), wrist=(0, .61, -.11), thigh=(0, .115, -.82), knee=(.01, .125, -1.08), ankle=(0, .125, -1.30))


def arms(m, sleeve, cuff, paw, wide=1.):
    for s in (1, -1):
        L = [C((0, s * .195, -.11), (0, s * .42, -.11), .096 * wide, .074 * wide, .05), C((0, s * .42, -.11), (0, s * .585, -.11), .074 * wide, .066 * wide, .05)]
        put(m, carve(L, .012, 1700, sleeve, disp=lambda P: folds(P[..., [0, 2, 1]], .006, 13)), 'cloth')
        put(m, carve([C((0, s * .555, -.11), (0, s * .610, -.11), .080 * wide, .082 * wide, .02)], .011, 500, cuff), 'cloth')
        # round paw: three thick fingers and a thumb
        H = [E((0, s * .665, -.11), (.072, .070, .046), .03)]
        for x in (-.044, 0, .044): H += [C((x, s * .70, -.11), (x * 1.16, s * (.765 + (.010 if x == 0 else 0)), -.118), .031, .030, .016)]
        H += [C((.040, s * .640, -.11), (.092, s * .690, -.114), .029, .028, .025)]
        put(m, carve(H, .0085, 1900, paw), 'cloth')


def scarf(m, col, knot=1, drop=.30):
    rs = random.Random(3); ring = []
    for j in range(3):
        n = 18
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            f = lambda q: ((.205 + .02 * j + .012 * math.sin(q * 5 + j * 2)) * math.cos(q), (.215 + .02 * j + .012 * math.sin(q * 4 + j)) * math.sin(q), .045 - j * .045 + .02 * math.cos(q) * (-1) + .014 * math.sin(q * 3 + j * 1.7))
            ring.append(C(f(a), f(b), .040, .040, .016))
    c = rgb(col)
    dots = lambda V: c * (.80 + .3 * noise3(V, 12))[:, None] * (1 - .25 * ss(.0, -.10, V[:, 2]))[:, None]
    put(m, carve(ring, .012, 3600, dots), 'cloth')
    # kerchief point lying over the chest
    pr = [E((.03, 0, -.12), (.268, .262, .33), .02)]
    w = lambda P: np.maximum.reduce([ab(P[..., 1]) - .20 * np.clip((P[..., 2] + drop) / (drop - .02), 0, 1), .10 - P[..., 0], P[..., 2] - .01, -P[..., 2] - drop])
    put(m, carve(pr, .011, 1500, dots, offset=.034, clip=lambda P: np.maximum(w(P), -(solid(pr, P) - .012)), disp=lambda P: folds(P, .010, 9)), 'cloth')
    put(m, carve([E((-.255, .0, .0), (.045, .05, .045), .02), C((-.26, .02, -.01), (-.33, .09, -.12), .026, .040, .02), C((-.26, -.02, -.01), (-.34, -.07, -.14), .026, .042, .02)], .012, 500, dots), 'cloth')


def button(m, p, r=.022, c=BRASS):
    m.cyl(r, .014, c, p, (0, math.pi / 2, 0), 'metal', seg=16, bevel=.005).torus(r * .72, r * .16, c, (p[0] + .007, p[1], p[2]), (0, math.pi / 2, 0), 'metal', 16, 6)


TORSO = [E((0, 0, -.50), (.235, .250, .27), .08), E((.01, 0, -.22), (.195, .235, .20), .08), E((-.01, .125, -.11), (.100, .10, .095), .07), E((-.01, -.125, -.11), (.100, .10, .095), .07), C((0, 0, -.11), (0, 0, .05), .125, .115, .06), E((0, 0, -.72), (.215, .235, .13), .07)]


def legs(m, trouser, boot, turnup=None):
    for s in (1, -1):
        L = [C((0, s * .115, -.78), (.01, s * .125, -1.08), .122, .100, .05), C((.01, s * .125, -1.08), (0, s * .125, -1.24), .100, .098, .05)]
        put(m, carve(L, .013, 1700, weave(trouser), disp=lambda P: folds(P, .006, 10)), 'cloth')
        put(m, carve([C((0, s * .125, -1.205), (0, s * .125, -1.235), .112, .112, .02)], .012, 420, weave(turnup or trouser)), 'cloth')
        B = [C((0, s * .125, -1.24), (0, s * .125, -1.33), .088, .092, .03), E((.030, s * .128, -1.365), (.135, .098, .072), .05), E((.115, s * .130, -1.355), (.110, .104, .080), .05)]
        put(m, carve(B, .011, 1500, lambda V: rgb(boot) * (.92 + .16 * noise3(V, 10))[:, None]), 'cloth')
        put(m, carve([E((.060, s * .128, -1.425), (.180, .112, .030), .01)], .010, 420, weave('#3a2320'), clip=lambda P: ab(P[..., 2] + 1.425) - .0175), 'cloth')


# Heights measured from the character's origin, at scale 1
SOLE, SEAT = 1.4425, .905


# ================================================================= fox
def fox():
    O, O2, W, K = map(rgb, ('#f5802b', '#dd5f1a', '#fff6e8', '#4a2620')); n = 'fox'
    P = [E((-.01, 0, .315), (.262, .292, .262), .06), E((.20, 0, .165), (.200, .138, .092), .07), E((.09, 0, .085), (.15, .14, .07), .06), C((-.02, 0, .12), (0, 0, -.02), .135, .13, .08)]
    P += both(lambda s: [E((.05, s * .175, .185), (.165, .140, .120), .08), C((.02, s * .22, .20), (-.05, s * .385, .175), .095, .022, .07), C((.03, s * .20, .13), (-.03, s * .345, .075), .085, .020, .06)])
    P += [C((.06, 0, .54), (.03, .02, .635), .045, .014, .05), C((.05, -.02, .54), (.05, -.055, .61), .035, .010, .04)]
    def paint(V):
        x, y, z = V[:, 0], ab(V[:, 1]), V[:, 2]; c = lerp(O, O2, ss(.05, -.22, x) * .7)
        zb = .185 + .055 * ss(.06, .20, y) - .03 * ss(.20, .36, x) * ss(.10, .0, y); c = lerp(c, W, ss(.014, -.014, z - zb) * ss(-.10, .0, x))
        c = lerp(c, W, ss(.030, .016, np.sqrt(((y - .112) / 1.5) ** 2 + (z - .492) ** 2)) * ss(.0, .1, x) * .0); return blush(V, c, (.15, .225, .185))
    fur = lambda V: (.35 + .65 * ss(.20, .34, ab(V[:, 1]))) * ss(.0, .12, around(V, n)) * ss(.36, .24, V[:, 0])
    N = ([E((.395, 0, .222), (.040, .054, .038), .02), E((.390, 0, .205), (.030, .034, .032), .02)], '#231318')
    def extra(m):
        M = xf((-.050, 0, .515), (0, -.20, 0), (.80, .80, .86)); c0 = rgb('#3f78c4')
        crown = [E((-.01, 0, .10), (.285, .295, .125), .03), C((0, 0, .02), (0, 0, .06), .27, .275, .02)]
        put(m, carve(crown, .014, 2600, lambda V: c0 * (.92 + .16 * noise3(V, 9))[:, None], disp=lambda P: .010 * np.sin(np.arctan2(P[..., 1], P[..., 0]) * 14) * ss(.10, .04, P[..., 2]), clip=lambda P: .005 - P[..., 2]), 'cloth', M)
        put(m, carve([C((0, 0, .015), (0, 0, .045), .28, .28, .01)], .012, 1000, '#2a5596', clip=lambda P: np.maximum(-P[..., 2] - .018, P[..., 2] - .055)), 'cloth', M)
        peak = [E((.20, 0, .02), (.23, .235, .07), .01)]
        put(m, carve(peak, .010, 1500, weave('#2a5596'), clip=lambda P: np.maximum.reduce([.19 - P[..., 0] - ab(P[..., 1]) * .10, -(solid(peak, P) + .022), -P[..., 2] + .005])), 'cloth', M)
        for s in (1, -1): q = M @ Vector((.262, s * .092, .135)); m.torus(.056, .015, BRASS, q, (0, 1.05, s * .25), seg=28, sub=10).ball(.049, '#7fd4e8', q, (0, 1.05, s * .25), (1, 1, .42), 'eye', 20)
        m.tube([M @ Vector((.295, -.03, .14)), M @ Vector((.295, .03, .14))], .011, '#4a2a18', 'cloth', 8)
    finish(n, head=toonhead(n, P, paint, fur, (.142, .100, .070, .030, .335), N, extra)); eye_parts(n, '#9be04a', '#2f8f3c', '#f07a26', '#3a1c1a'); brow(n, '#8a3a12')
    for s, k in ((1, 'earL'), (-1, 'earR')):
        o = [C((0, 0, -.03), (-.015, s * .045, .16), .108, .080, .04), C((-.015, s * .045, .16), (-.02, s * .075, .30), .080, .020, .05)]; i = [C((.092, s * .012, .02), (.060, s * .046, .15), .066, .046, .02), C((.060, s * .046, .15), (.030, s * .070, .24), .046, .010, .02)]
        finish(n, **{k: ear_mesh(o, i, '#f07a26', '#ffe3c8', ('#4a2620', .21))})
    b = Model('b'); red = weave('#e0392f'); put(b, carve(TORSO, .016, 3000, red, offset=.010, disp=lambda P: folds(P, .006, 9)), 'cloth'); T = TORSO
    def over(P): x, y, z = P[..., 0], ab(P[..., 1]), P[..., 2]; bib = np.maximum.reduce([y - .135, z + .11, .02 - x]); st = np.maximum.reduce([ab(y - .115) - .030, z - .06, -z - .25]); low = z + .42 - .06 * ss(.1, .2, y); return np.minimum.reduce([low, bib, st])
    put(b, carve(T, .011, 5200, lambda V: rgb('#4a7fc4') * (.90 + .20 * noise3(V, 9))[:, None], offset=.034, clip=lambda P: np.maximum(over(P), -(solid(T, P) - .008)), disp=lambda P: folds(P, .005, 10)), 'cloth')
    pk = [E((.215, 0, -.27), (.05, .085, .075), .01)]; put(b, carve(pk, .009, 500, weave('#3c6cac'), clip=lambda P: np.maximum(ab(P[..., 1]) - .07, ab(P[..., 2] + .27) - .06)), 'cloth')
    for s in (1, -1): button(b, (.262, s * .108, -.135), .028)
    legs(b, '#4a7fc4', '#8a4a28', '#6d9ad8'); sc = Model('s'); scarf(sc, '#ffc93c'); am = Model('a'); arms(am, red, weave('#fff3da'), weave('#fff6e8')); finish(n, body=b, arms=am, scarf=sc)


# ================================================================= raccoon
def raccoon():
    G, D, L = map(rgb, ('#a9a3b8', '#3a3346', '#fbf6f2')); n = 'raccoon'
    P = [E((-.01, 0, .305), (.262, .300, .255), .06), E((.17, 0, .165), (.185, .140, .092), .07), E((.08, 0, .085), (.15, .14, .07), .06), C((-.02, 0, .12), (0, 0, -.02), .14, .13, .08)]
    P += both(lambda s: [E((.05, s * .180, .180), (.165, .140, .120), .08), C((.02, s * .23, .20), (-.05, s * .395, .185), .095, .022, .07), C((.03, s * .21, .13), (-.03, s * .355, .085), .085, .020, .06)])
    P += [C((.07, 0, .52), (.05, .02, .60), .045, .014, .05), C((.06, .0, .52), (.05, -.05, .585), .035, .010, .04)]
    def paint(V):
        x, y, z = V[:, 0], ab(V[:, 1]), V[:, 2]; c = np.tile(G, (len(V), 1)); front = ss(-.06, .04, x)
        c = lerp(c, L, ss(.205, .180, z - .05 * ss(.05, .15, y)) * front)
        d = np.sqrt(((y - .135) / .150) ** 2 + ((z - .315 + (y - .11) * .55) / .118) ** 2); c = lerp(c, L, ss(1.36, 1.24, d) * front * ss(.30, .34, z)); c = lerp(c, D, ss(1.04, .96, d) * front)
        c = lerp(c, L, ss(.030, .018, y) * ss(.25, .29, z) * ss(.50, .44, z) * front * .9); return blush(V, c, (.15, .230, .150), .065, '#ff9a9a', .5)
    fur = lambda V: (.35 + .65 * ss(.20, .34, ab(V[:, 1]))) * ss(.0, .12, around(V, n)) * ss(.33, .22, V[:, 0])
    N = ([E((.350, 0, .222), (.040, .056, .038), .02), E((.345, 0, .205), (.030, .034, .032), .02)], '#231318')
    def extra(m):
        M = xf((-.070, 0, .505), (0, -.16, .0), (.84, .84, .90)); cr = [E((.01, 0, .065), (.285, .285, .110), .03)]
        put(m, carve(cr, .013, 2600, lambda V: rgb('#b0703a') * (.90 + .20 * noise3(V, 9))[:, None], disp=lambda P: -.008 * ss(.02, .0, ab(np.sin(np.arctan2(P[..., 1], P[..., 0]) * 3)) * .1), clip=lambda P: .012 - P[..., 2]), 'cloth', M)
        pk = [E((.18, 0, .02), (.23, .215, .06), .01)]; put(m, carve(pk, .010, 1100, weave('#8a5228'), clip=lambda P: np.maximum.reduce([.20 - P[..., 0], -(solid(pk, P) + .020), .008 - P[..., 2]])), 'cloth', M); m.ball(.024, '#8a5228', M @ Vector((.01, 0, .178)), cls='cloth', seg=12)
    finish(n, head=toonhead(n, P, paint, fur, (.140, .100, .068, .030, .300), N, extra)); eye_parts(n, '#ffb53a', '#b4601a', '#3a3346', '#17121e'); brow(n, '#fbf6f2')
    for s, k in ((1, 'earL'), (-1, 'earR')):
        o = [E((0, 0, .070), (.060, .104, .110), .03), E((0, 0, -.02), (.07, .09, .06), .04)]; i = [E((.060, 0, .062), (.045, .070, .076), .02)]; finish(n, **{k: ear_mesh(o, i, '#8c859c', '#ffd9d2', None, 1200)})
    st = weave('#fff3da'); b = Model('b'); put(b, carve(TORSO, .016, 3000, st, offset=.010, disp=lambda P: folds(P, .006, 9)), 'cloth')
    def vest(P): x, y, z = P[..., 0], ab(P[..., 1]), P[..., 2]; fr = np.where(x > 0, (.030 + .13 * ss(-.45, -.05, z) + .05 * ss(-.55, -.70, z)) - y, -1.); return np.maximum.reduce([fr, z + .035, -z - .66])
    put(b, carve(TORSO, .011, 5200, lambda V: rgb('#a8623a') * (.90 + .20 * noise3(V, 8))[:, None], offset=.036, clip=lambda P: np.maximum(vest(P), -(solid(TORSO, P) - .010)), disp=lambda P: folds(P, .005, 8)), 'cloth')
    for z in (-.36, -.46, -.56): button(b, (.262, .055, z), .020)
    put(b, carve([E((0, 0, -.70), (.232, .252, .20), .01)], .011, 900, weave('#6b3d22'), offset=.028, clip=lambda P: ab(P[..., 2] + .70) - .034), 'cloth'); b.box((.022, .11, .085), BRASS, (.272, 0, -.70), cls='metal', bevel=.012).box((.03, .06, .045), '#6b3d22', (.276, 0, -.70), cls='cloth', bevel=.006)
    legs(b, '#5f8a6a', '#7a4426', '#7ba886'); sc = Model('s'); scarf(sc, '#2fb069'); am = Model('a'); arms(am, st, weave('#f0dcb4'), weave('#4a4258')); finish(n, body=b, arms=am, scarf=sc)


# ================================================================= rabbit
def rabbit():
    Cc, H = map(rgb, ('#ecc79c', '#fffaf2')); n = 'rabbit'
    P = [E((-.01, 0, .315), (.248, .272, .275), .06), E((.08, 0, .095), (.14, .125, .07), .06), E((.12, 0, .165), (.150, .125, .085), .05), C((-.02, 0, .12), (0, 0, -.02), .13, .125, .08)]
    P += both(lambda s: [E((.185, s * .052, .185), (.095, .078, .062), .025), E((.04, s * .165, .185), (.155, .130, .125), .08), C((.02, s * .20, .16), (-.03, s * .315, .11), .085, .020, .06)])
    P += [C((.05, 0, .54), (.08, .0, .635), .045, .014, .05), C((.04, .03, .54), (.05, .075, .62), .034, .010, .04), C((.04, -.03, .54), (.05, -.06, .615), .034, .010, .04)]
    def paint(V):
        x, y, z = V[:, 0], ab(V[:, 1]), V[:, 2]; c = np.tile(Cc, (len(V), 1)); front = ss(-.06, .05, x)
        c = lerp(c, H, ss(.235, .205, z - .02 * ss(.08, .16, y)) * front); c = lerp(c, H, ss(1.22, 1.10, around(V, n, 0)) * front); c = lerp(c, H, ss(.030, .016, y) * ss(.34, .40, z) * ss(.60, .54, z) * front); return blush(V, c, (.14, .200, .195), .070, '#ff9a96', .6)
    fur = lambda V: (.35 + .5 * ss(.17, .30, ab(V[:, 1]))) * ss(.0, .12, around(V, n)) * ss(.28, .18, V[:, 0])
    N = ([E((.282, 0, .238), (.026, .040, .026), .014), E((.280, 0, .222), (.020, .018, .022), .014)], '#f0707c')
    finish(n, head=toonhead(n, P, paint, fur, (.140, .078, .062, .022, .262), N, lambda m: None, (.032, .042))); eye_parts(n, '#5cc4f2', '#1c6cb0', '#f0d2ac', '#4a2c26'); brow(n, '#a87446')
    for s, k in ((1, 'earL'), (-1, 'earR')):
        o = [C((0, 0, -.02), (-.02, s * .030, .20), .066, .092, .04), C((-.02, s * .030, .20), (-.03, s * .060, .40), .092, .074, .04), C((-.03, s * .060, .40), (-.02, s * .078, .54), .074, .026, .04)]
        i = [C((.066, s * .010, .06), (.062, s * .030, .22), .034, .062, .02), C((.062, s * .030, .22), (.040, s * .058, .40), .062, .044, .02), C((.040, s * .058, .40), (.015, s * .074, .49), .044, .010, .02)]
        finish(n, **{k: ear_mesh(o, i, '#e8c096', '#ffb8b4', None, 2000, .4)})
    b = Model('b'); put(b, carve(TORSO, .016, 3000, weave('#fff3da'), offset=.010, disp=lambda P: folds(P, .006, 9)), 'cloth')
    def coat(P): x, y, z = P[..., 0], ab(P[..., 1]), P[..., 2]; return np.maximum.reduce([np.where(x > 0, .045 + .10 * ss(-.40, -.02, z) - y, -1.), z + .02, -z - .74])
    red = lambda V: rgb('#c8374a') * (.90 + .20 * noise3(V, 8))[:, None]
    put(b, carve(TORSO, .011, 5600, red, offset=.036, clip=lambda P: np.maximum(coat(P), -(solid(TORSO, P) - .010)), disp=lambda P: folds(P, .005, 8)), 'cloth')
    for z in (-.30, -.42, -.54): button(b, (.258, .078, z), .022); button(b, (.258, -.078, z), .022)
    put(b, carve([E((-.29, 0, -.68), (.10, .10, .10), .04), E((-.33, .04, -.64), (.06, .06, .06), .04), E((-.33, -.04, -.70), (.06, .06, .06), .04)], .014, 800, '#fffaf2'), 'cloth')
    legs(b, '#8f7a5e', '#7a4426', '#ab9674'); sc = Model('s'); scarf(sc, '#3fa7e0', drop=.24); am = Model('a'); arms(am, red, weave('#ffc93c'), weave('#fff3e4')); finish(n, body=b, arms=am, scarf=sc)


# ================================================================= beaver
def beaver():
    B, T = map(rgb, ('#a8693a', '#f2cf9c')); n = 'beaver'
    P = [E((-.01, 0, .315), (.265, .300, .265), .06), E((.09, 0, .090), (.15, .145, .07), .06), E((.14, 0, .165), (.165, .140, .090), .05), C((-.02, 0, .12), (0, 0, -.02), .15, .14, .08)]
    P += both(lambda s: [E((.215, s * .064, .180), (.105, .090, .070), .025), E((.05, s * .185, .185), (.165, .145, .130), .08), C((.02, s * .22, .17), (-.03, s * .36, .12), .095, .024, .06)])
    P += [C((.06, 0, .53), (.06, .0, .61), .045, .014, .05)]
    def paint(V):
        x, y, z = V[:, 0], ab(V[:, 1]), V[:, 2]; c = np.tile(B, (len(V), 1)); front = ss(-.02, .08, x)
        c = lerp(c, T, ss(.245, .215, z - .02 * ss(.08, .16, y)) * front * ss(.27, .22, y)); c = lerp(c, T, ss(1.25, 1.12, around(V, n, 0)) * front); return blush(V, c, (.15, .220, .200), .070, '#ff9478', .6)
    fur = lambda V: (.35 + .55 * ss(.20, .33, ab(V[:, 1]))) * ss(.0, .12, around(V, n)) * ss(.31, .20, V[:, 0])
    N = ([E((.318, 0, .238), (.040, .064, .040), .02), E((.314, 0, .220), (.030, .038, .030), .02)], '#2c181a')
    def extra(m):
        M = xf((-.045, 0, .520), (0, -.16, 0), (.80, .80, .84)); navy = weave('#34509a')
        put(m, carve([E((.0, 0, .150), (.330, .330, .070), .03), C((0, 0, .0), (0, 0, .11), .270, .295, .02)], .013, 2800, navy, clip=lambda P: .0 - P[..., 2]), 'cloth', M)
        m.torus(.262, .010, BRASS, M @ Vector((0, 0, .150)), (0, -.16, 0), 'metal', 44, 8); put(m, carve([C((0, 0, .02), (0, 0, .06), .282, .284, .01)], .011, 1300, weave('#e0392f'), clip=lambda P: ab(P[..., 2] - .040) - .036), 'cloth', M)
        pk = [E((.19, 0, .01), (.23, .232, .075), .01)]; put(m, carve(pk, .010, 1500, '#1f2440', clip=lambda P: np.maximum.reduce([.20 - P[..., 0] - ab(P[..., 1]) * .12, -(solid(pk, P) + .020), -P[..., 2] - .01])), 'eye', M)
        q = M @ Vector((.300, 0, .085)); m.cyl(.042, .016, BRASS, q, (0, math.pi / 2 - .16, 0), 'metal', seg=24, bevel=.006)
    finish(n, head=toonhead(n, P, paint, fur, (.140, .092, .066, .026, .292), N, extra, (.040, .056))); eye_parts(n, '#c98a4a', '#6a3a1a', '#b07040', '#2e1810'); brow(n, '#5a3018')
    for s, k in ((1, 'earL'), (-1, 'earR')): finish(n, **{k: ear_mesh([E((0, 0, .045), (.045, .078, .082), .03), E((0, 0, -.02), (.06, .07, .05), .04)], [E((.045, 0, .042), (.032, .052, .054), .015)], '#96592e', '#f0b48c', None, 900)})
    TT = [E((0, 0, -.50), (.262, .275, .28), .08)] + TORSO[1:]; b = Model('b'); put(b, carve(TT, .017, 1800, weave('#fff6e4'), offset=.006), 'cloth')
    def jk(P): x, y, z = P[..., 0], ab(P[..., 1]), P[..., 2]; return np.maximum.reduce([np.where(x > 0, .012 + .115 * ss(-.24, .0, z) - y, -1.), z - .0, -z - .80])
    blue = lambda V: rgb('#3f62b4') * (.90 + .20 * noise3(V, 8))[:, None]
    put(b, carve(TT, .011, 6200, blue, offset=.036, clip=lambda P: np.maximum(jk(P), -(solid(TT, P) - .008)), disp=lambda P: folds(P, .005, 7)), 'cloth')
    for s in (1, -1):
        lp = lambda P, s=s: np.maximum.reduce([ab(P[..., 1] * s - (.03 + .135 * ss(-.24, .0, P[..., 2]))) - .045 * ss(-.27, -.10, P[..., 2]), P[..., 2] - .0, -P[..., 2] - .27, -P[..., 0]])
        put(b, carve(TT, .010, 900, weave('#2c4688'), offset=.052, clip=lambda P: np.maximum(lp(P), -(solid(TT, P) - .034))), 'cloth')
        for z in (-.31, -.42, -.53): button(b, (.292, s * .062, z), .024)
    b.tube([(.300, .062, -.42), (.312, .10, -.50), (.285, .155, -.50), (.262, .19, -.60)], .006, BRASS, 'metal', 6)
    legs(b, '#34509a', '#4a3040', '#4a6cc0'); sc = Model('s'); scarf(sc, '#fff3da', drop=.12); am = Model('a'); arms(am, blue, weave('#ffc93c'), weave('#8a5230')); finish(n, body=b, arms=am, scarf=sc)
    g = Model('l')  # lantern, hangs from its ring at the origin
    g.torus(.050, .009, '#4a4660', (0, 0, -.045), (math.pi / 2, 0, 0), 'iron', 22, 8).lathe([(.02, 0), (.055, .01), (.060, .03), (.03, .055), (.02, .075)], BRASS, (0, 0, -.165), cls='metal', seg=24).cyl(.055, .12, '#ffd36a', (0, 0, -.235), cls='glow', seg=20).cyl(.080, .045, BRASS, (0, 0, -.315), cls='metal', seg=26, bevel=.015)
    for k in range(4): a = k * math.pi / 2 + .78; g.tube([(math.cos(a) * .064, math.sin(a) * .064, -.165), (math.cos(a) * .072, math.sin(a) * .072, -.235), (math.cos(a) * .064, math.sin(a) * .064, -.30)], .005, BRASS, 'metal', 6)
    finish(n, lantern=g)


def eyeball(m, p, r, iris, iris2, yaw):
    """One sculpted ball: sclera, fibrous iris with a dark rim, deep pupil, raised cornea."""
    g = Vector((math.cos(yaw), math.sin(yaw), -.02)).normalized(); b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=int(56 * Q_), v_segments=int(44 * Q_), radius=1)
    for v in b.verts:
        t = v.co.z; v.co *= r * (1 + .055 * max(0, (t - .78) / .22) ** .8)
    Q = g.to_track_quat('Z', 'X').to_matrix().to_4x4(); a, c = rgb(iris), rgb(iris2)

    def col(co, n):
        d = co.normalized(); th = math.acos(max(-1, min(1, d.z))); ph = math.atan2(d.y, d.x)
        if th < .285: return (.006, .004, .008)
        if th < .64:
            q = (th - .285) / .355; f = .5 + .5 * math.sin(ph * 23 + math.sin(ph * 7) * 2) * math.sin(ph * 11 + 1)
            x = a * (1 - q) + c * q; x = x * (.62 + .55 * f * (1 - abs(q - .5))) * (1.25 - .35 * d.x)
            return tuple(np.clip(x * (1 if q < .84 else 1 - (q - .84) / .16 * .85), 0, 1))
        s = rgb('#fbf5ee') * (1 - .22 * ss(1.0, 1.7, th)); return tuple(s * (1 if th > .70 else .55 + .45 * (th - .64) / .06))
    m.add(b, 'eye', col, Matrix.Translation(p) @ Q)
    up = Q @ Vector((.30, .20, 0)); m.ball(r * .105, '#ffffff', Vector(p) + (Q @ Vector((.33, .26, .955))).normalized() * r * 1.045, cls='glow', seg=10)


def socket(V, eyes, r): return np.minimum(*[np.linalg.norm(V - [eyes[0], s * eyes[1], eyes[2]], axis=1) for s in (1, -1)]) - r
def mouthline(V, pts): return np.minimum.reduce([near(V, a, b) for s in (1, -1) for a, b in zip([(x, y * s, z) for x, y, z in pts], [(x, y * s, z) for x, y, z in pts][1:])])
def crease(pts, r=.010, k=.014): return [cut(C((a[0], a[1] * s, a[2]), (b[0], b[1] * s, b[2]), r, r, k)) for s in (1, -1) for a, b in zip(pts, pts[1:])]


def tail(name, L, rad, colour, tris=2600, fl=1.):
    n = 26; pr = []
    for i in range(n - 1):
        a, b = i / (n - 1), (i + 1) / (n - 1); pr.append(C((0, 0, a * L), (0, 0, b * L), rad(a), rad(b), .03))
    m = Model(name); put(m, carve(pr, .016, tris, lambda V: colour(np.clip(V[:, 2] / L, 0, 1) + (noise3(V, 9) - .5) * .05, V), lambda V: fl * (.35 + .65 * ss(.02, .25, V[:, 2] / L)), smooth=2, disp=lambda P: (noise3(P * [1, 1, .4], 9) - .5) * .03), 'fur'); R.append(m.build(ao=False))


bell = lambda b0, pk, at=.55: lambda t: (b0 + pk * (math.sin(math.pi * min(1, t / (2 * at))) if t < at else math.cos(math.pi / 2 * (t - at) / (1 - at)) ** .75)) * (1 if t < .985 else .5) + .004


def tails():
    band = lambda f, a, b, ph=0: lambda t, V: lerp(rgb(a), rgb(b), ss(-.25, .25, np.sin(t * f + ph)))
    tail('tailFox', 1.5, bell(.045, .125, .52), lambda t, V: lerp(lerp(rgb('#d95f1c'), rgb('#a63c0c'), ss(.3, .72, t) * .6), rgb('#fff2df'), ss(.72, .78, t)))
    tail('tailRaccoon', 1.35, bell(.05, .095, .50), band(36, '#a19aa6', '#29222f', -1.2))
    tail('tailPanda', 1.55, bell(.05, .095, .50), band(34, '#a8411c', '#e8a468', .4))
    tail('tailWolf', 1.45, bell(.045, .110, .55), lambda t, V: lerp(lerp(rgb('#8d8996'), rgb('#4d4a58'), ss(.0, .06, V[:, 0]) * .8), rgb('#1f1b24'), ss(.76, .84, t)))
    m = Model('tailLion'); L = 1.5  # sleek stem, long tassel
    put(m, carve([C((0, 0, 0), (0, 0, L * .8), .050, .034, .02)], .012, 1300, lambda V: rgb('#c98a3e') * (.85 + .3 * noise3(V, 12))[:, None], .16, smooth=2), 'fur')
    put(m, carve([E((0, 0, L * .84), (.085, .085, .17), .04), C((0, 0, L * .86), (0, 0, L * 1.04), .06, .012, .04)], .012, 1100, '#4a2412', 1., smooth=2), 'fur'); R.append(m.build(ao=False))
    m = Model('tailBeaver'); scale = lambda V: rgb('#3c2a26') * (.55 + .75 * ss(.0, .30, np.minimum(ab(np.sin((V[:, 2] + V[:, 1]) * 48)), ab(np.sin((V[:, 2] - V[:, 1]) * 48)))))[:, None]
    put(m, carve([C((0, 0, 0), (0, 0, .22), .085, .07, .05)], .015, 600, '#6e3d1c', .7), 'fur'); put(m, carve([E((0, 0, .52), (.042, .20, .36), .05), C((0, 0, .12), (0, 0, .35), .06, .05, .06)], .012, 3000, scale, disp=lambda P: .010 * ss(.0, .3, np.minimum(ab(np.sin((P[..., 2] + P[..., 1]) * 48)), ab(np.sin((P[..., 2] - P[..., 1]) * 48))))), 'eye'); R.append(m.build(dist=.2, strength=.4))


def wild():
    S, S2, Wt = map(rgb, ('#c08a52', '#8d5c30', '#f3dcb4')); m = Model('prairie'); ey = (.075, .080, .685); r = .036
    P = [E((-.01, 0, .24), (.17, .18, .25), .07), E((.01, 0, .46), (.125, .13, .15), .07), E((0, 0, .665), (.115, .115, .11), .05), C((.07, 0, .645), (.165, 0, .625), .075, .040, .04)]
    P += both(lambda s: [E((.06, s * .065, .635), (.075, .06, .055), .03), E((-.03, s * .105, .735), (.022, .035, .035), .02), C((.05, s * .11, .43), (.145, s * .085, .37), .042, .034, .03), C((.145, s * .085, .37), (.19, s * .03, .40), .034, .028, .02), E((.08, s * .10, .02), (.12, .055, .035), .03), cut(E((ey[0] + .015, s * ey[1], ey[2]), (r * 1.1, r, r), .015))])
    put(m, carve(P, .0115, 3600, lambda V: lerp(lerp(S, S2, ss(.0, -.12, V[:, 0]) * .8), Wt, ss(.02, .08, V[:, 0]) * ss(.60, .52, V[:, 2]) + ss(.10, .14, V[:, 0]) * ss(.64, .61, V[:, 2])), lambda V: .75 * ss(.17, .11, V[:, 0])), 'fur')
    m.ball(.017, '#1c1014', (.200, 0, .640), cls='eye', seg=12)
    for s in (1, -1): m.ball(r, '#140b10', (ey[0], s * ey[1], ey[2]), cls='eye', seg=18).ball(.007, '#ffffff', (ey[0] + .024, s * (ey[1] + .02), ey[2] + .016), cls='glow', seg=6)
    R.append(m.build(dist=.3, strength=.6))
    F1, F2, F3 = map(rgb, ('#5fa83a', '#2f6e26', '#e4efb0')); m = Model('frog')
    P = [E((-.02, 0, .12), (.20, .165, .11), .05), E((.11, 0, .15), (.12, .145, .085), .05)] + both(lambda s: [E((.10, s * .080, .235), (.055, .052, .050), .025), C((-.10, s * .15, .09), (.05, s * .235, .06), .070, .045, .03), C((.05, s * .235, .06), (-.08, s * .25, .02), .040, .028, .02), C((-.08, s * .25, .02), (.06, s * .30, .012), .022, .018, .015), C((.12, s * .12, .10), (.16, s * .19, .02), .038, .026, .02), C((.16, s * .19, .02), (.23, s * .22, .010), .020, .014, .01), C((.16, s * .19, .02), (.24, s * .17, .010), .018, .013, .01)]) + crease([(.225, 0, .125), (.19, .085, .125), (.11, .135, .145)], .006, .01)
    put(m, carve(P, .010, 3400, lambda V: lerp(lerp(F1, F2, ss(.62, .70, noise3(V, 11))), F3, ss(.10, .06, V[:, 2]) * ss(.2, .14, ab(V[:, 1])))), 'eye')
    for s in (1, -1): eyeball(m, (.115, s * .088, .245), .042, '#f0b428', '#a86a10', s * .5)
    R.append(m.build(dist=.25, strength=.5))
    m = Model('birdBody'); K, W_ = rgb('#4b342c'), rgb('#f4ece0')
    put(m, carve([E((0, 0, 0), (.36, .13, .12), .06), C((.25, 0, .03), (.46, 0, .06), .095, .075, .05), E((.47, 0, .07), (.085, .070, .068), .03), C((.52, 0, .065), (.60, 0, .035), .036, .010, .02), C((-.28, 0, 0), (-.55, 0, .0), .075, .05, .05), E((-.58, 0, .0), (.16, .13, .02), .04)], .018, 900, lambda V: lerp(lerp(K * 1., W_, ss(.30, .36, V[:, 0])), rgb('#f0a828'), ss(.53, .55, V[:, 0]))), 'cloth'); R.append(m.build(ao=False))
    m = Model('birdWing'); V, F, Cc = [], [], []
    def feather(o, d, L, w, c):
        k = len(V); d = Vector(d).normalized(); s = d.cross(Vector((0, 0, 1))).normalized()
        for t, q in ((0, .55), (.45, 1), (.8, .85), (1, .12)):
            p = Vector(o) + d * L * t + Vector((0, 0, -.03 * t * t)); V.extend([(p - s * w * q)[:], (p + s * w * q)[:]]); c_ = tint(c, 1 - .35 * t); Cc.extend([c_, tint(c_, 1.2)])
        for i in range(3): F.append([k + i * 2, k + i * 2 + 1, k + i * 2 + 3, k + i * 2 + 2])
    for i in range(9): t = i / 8; feather((.10 - t * .05, .55 + t * .55, .035), (-.75 + t * .85, .25 + t * .9, 0), .52, .055, '#3a2822')
    for i in range(9): t = i / 8; feather((.05, .06 + t * .55, .03), (-1, .06 + t * .15, 0), .40 - t * .02, .055, '#4b342c')
    for i in range(12): t = i / 11; feather((.13 - t * .03, .04 + t * 1.0, .045), (-1, .2, 0), .20, .055, '#7a5a44')
    m.raw(V, F, Cc, 'leaf'); R.append(m.build(ao=False))


# ------------------------------------------------------------------ posing for stills
def bone_weights(V, limb=False):
    """Same rules as crew.js: rows are points, columns follow BONES"""
    x, y, z = V[:, 0], V[:, 1], V[:, 2]; a = ab(y); W = np.zeros((len(V), len(BONES)), 'f'); ix = {n: i for i, n in enumerate(BONES)}
    arm = np.full(len(V), float(limb), 'f'); leg = ss(-.79, -.87, z) * (1 - arm); body = 1 - arm - leg; up = ss(-.74, -.56, z); up2 = ss(-.50, -.32, z)
    W[:, ix['hips']] = body * (1 - up); W[:, ix['spine']] = body * up * (1 - up2); W[:, ix['chest']] = body * up * up2
    el, wr, kn, an = ss(.37, .47, a), ss(.585, .635, a), ss(-1.03, -1.13, z), ss(-1.27, -1.325, z)
    for s, k in ((1, 'L'), (-1, 'R')):
        m = (y * s > 0) * 1.; W[:, ix['shoulder' + k]] = arm * m * (1 - el); W[:, ix['elbow' + k]] = arm * m * el * (1 - wr); W[:, ix['wrist' + k]] = arm * m * el * wr
        W[:, ix['thigh' + k]] = leg * m * (1 - kn); W[:, ix['knee' + k]] = leg * m * kn * (1 - an); W[:, ix['ankle' + k]] = leg * m * kn * an
    return W
BONES = ['hips', 'spine', 'chest', 'shoulderL', 'elbowL', 'wristL', 'shoulderR', 'elbowR', 'wristR', 'thighL', 'kneeL', 'ankleL', 'thighR', 'kneeR', 'ankleR']
PARENT = dict(spine='hips', chest='spine', **{k + s: p + (s if p != 'chest' and p != 'hips' else '') for s in 'LR' for k, p in (('shoulder', 'chest'), ('elbow', 'shoulder'), ('wrist', 'elbow'), ('thigh', 'hips'), ('knee', 'thigh'), ('ankle', 'knee'))})
def joint(n): k, s = (n[:-1], 1 if n[-1] == 'L' else -1) if n[-1] in 'LR' else (n, 1); p = SKEL[k]; return Vector((p[0], p[1] * s, p[2]))


def arm_turn(s, side, fwd, twist):
    """side: 0 hangs, 90 straight out, 170 up. fwd swings it forward, twist turns the elbow (90 = forearm up when the arm is out)"""
    r = math.radians; return Matrix.Rotation(r(-fwd), 4, 'Y') @ Matrix.Rotation(r(s * (side - 90)), 4, 'X') @ Matrix.Rotation(r(-twist), 4, 'Y')


DOWN = (12, 6, 0, 18)
def skeleton(L=DOWN, R=DOWN, sit=False, lean=0, turn=0, tilt=0, legs_=None):
    """L, R: side, fwd, twist, elbow bend, optional wrist. Returns world matrices per bone."""
    r = math.radians; M = {}; lo = {n: Matrix.Identity(4) for n in BONES}
    lo['spine'] = Matrix.Rotation(r(lean * .5), 4, 'Y') @ Matrix.Rotation(r(turn * .5), 4, 'Z') @ Matrix.Rotation(r(tilt * .5), 4, 'X'); lo['chest'] = lo['spine'].copy()
    for k, s, q in (('L', 1, L), ('R', -1, R)):
        lo['shoulder' + k] = arm_turn(s, *q[:3]); lo['elbow' + k] = Matrix.Rotation(r(-s * q[3]), 4, 'Z'); lo['wrist' + k] = Matrix.Rotation(r(s * (q[4] if len(q) > 4 else 0)), 4, 'X')
        if sit: lo['thigh' + k] = Matrix.Rotation(r(s * 9), 4, 'Z') @ Matrix.Rotation(r(-84), 4, 'Y'); lo['knee' + k] = Matrix.Rotation(r(78), 4, 'Y')
        elif legs_: t, n = legs_[k == 'R']; lo['thigh' + k] = Matrix.Rotation(r(-t), 4, 'Y'); lo['knee' + k] = Matrix.Rotation(r(n), 4, 'Y'); lo['ankle' + k] = Matrix.Rotation(r(t - n), 4, 'Y')
    for n in BONES:
        P = PARENT.get(n); T = Matrix.Translation(joint(n)); M[n] = (M[P] if P else Matrix.Identity(4)) @ T @ lo[n] @ T.inverted()
    return M


def assemble(name, at=(0, 0, 0), yaw=0, scale=1., look=(0, 0, 0), L=DOWN, R=DOWN, open_=1., squint=.35, gaze=(0, 0), brows=(0, 0), hair=0, sit=False, lean=0, turn=0, tilt=0, legs_=None, lamp=True):
    """Poses a copy of a character for still renders."""
    N = bpy.data.objects; made = []; col = bpy.context.scene.collection; new = lambda key: (lambda e: (col.objects.link(e), e)[1])(bpy.data.objects.new(key, None))
    G = new('g'); G.location = at; G.rotation_euler = (0, 0, yaw); G.scale = [scale] * 3; M = skeleton(L, R, sit, lean, turn, tilt, legs_)
    def cp(key, par, mat=Matrix()):
        e = new(key); e.parent = par; e.matrix_local = mat
        for c in N[f'{name}_{key}'].children: o = c.copy(); o.parent = e; o.hide_render = False; col.objects.link(o); made.append(o)
        return e
    for o, limb in [(o, k == 'arms') for k in ('body', 'arms') for o in cp(k, G).children]:
        o.data = o.data.copy(); me = o.data; n = len(me.vertices); co = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); W = bone_weights(co, limb); h = np.concatenate([co, np.ones((n, 1), 'f')], 1); out = np.zeros((n, 3), 'f')
        for i, b in enumerate(BONES): out += W[:, i:i + 1] * (h @ np.array(M[b], 'f').T)[:, :3]
        me.vertices.foreach_set('co', out.reshape(-1)); me.update()
        if me.has_custom_normals:
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
                except Exception: pass
    cp('scarf', G, M['chest']); H = cp('head', G, M['chest'] @ xf((.02, 0, .04), look)); c, sc, yw = EYE[name]
    for s, e in ((1, 'L'), (-1, 'R')):
        cp(f'ear{e}', H, xf((EARS[name][0], s * EARS[name][1], EARS[name][2]), (-s * (.06 if name == 'rabbit' else .16), 0, 0)))
        E_ = xf((c[0], s * c[1], c[2]), (0, 0, s * yw), sc); cp('eye', H, E_); cp('iris', H, E_ @ xf((0, 0, 0), (0, -gaze[1], gaze[0] - s * yw * .55)))
        cp('lid', H, E_ @ xf((0, 0, 0), (-s * .24, 0, 0)) @ xf((0, 0, 0), (0, -1.12 * open_, 0))); cp('lidb', H, E_ @ xf((0, 0, 0), (0, 1.12 - squint * .55, 0)))
        bx, by, bz = BROW[name]; cp('brow', H, xf((bx, s * by, bz + brows[0] * .02), (-s * (.30 + brows[1]), -.35, s * .42), (1, s, 1)))
    if name == 'beaver' and lamp: p = M['wristR'] @ Vector((0, -.71, -.125)); cp('lantern', G, Matrix.Translation(p))
    bpy.context.view_layer.update()
    if hair:
        for o in list(made):
            if '__fur' in o.name: grow_hair(o, density=hair * 1.5, length=.026, radius=.0010, clump=.18, curl=.1, seed=len(o.name))
    return G


def everyone():
    reset(); random.seed(8); fox(); raccoon(); rabbit(); beaver(); tails(); wild(); return R


if __name__ == '__main__':
    import time; t = time.time(); everyone(); print('built', round(time.time() - t))
    print('TRIS', {r.name: sum(sum(len(p.vertices) - 2 for p in c.data.polygons) for c in r.children) for r in R})
    pack(ROOT + 'crew.bin', R)
    if '--preview' in sys.argv:
        for r in R:
            for c in r.children: c.hide_render = True
        WAVE = (100, 10, 90, 75)
        for i, n in enumerate(('fox', 'raccoon', 'rabbit', 'beaver')): assemble(n, (0, i * 1.12 - 1.68, 1.4425), hair=16000 if "--fast" in sys.argv else 30000, L=[WAVE, DOWN, DOWN, DOWN][i], R=[DOWN, (35, 20, 60, 95), WAVE, (30, 25, 0, 70)][i])
        preview('/tmp/pv/c1.png', (0, 0, 1.12), (6.6, .25, 1.7), (1500, 760), 52, samples=32)
