import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../models/train.bin')
random.seed(4)
reset()
TEAL, TEALD, CREAM, RED, REDD, BRASS, DARK, IRON = '#0c8f93', '#085a66', '#ffe9c4', '#c9251f', '#7e1420', '#f2a51c', '#241c30', '#4a4660'
WOOD, WOODD, WOODL = '#a8662f', '#6e3f1f', '#c98a48'
LX, LY = (0, math.pi / 2, 0), (math.pi / 2, 0, 0)  # cylinder along x / along y


def rivets(m, pts, r=.026, color=BRASS, cls='metal'):
    for q in pts:
        m.ball(r, color, q, cls=cls, seg=8)


def wheel(name, r, spokes, counter=False):
    m = Model(name)
    w = .17
    m.lathe([(r * .80, -w / 2), (r * .97, -w / 2), (r, -w / 2 + .02), (r, w / 2 - .05), (r * .985, w / 2 - .02), (r * .95, w / 2), (r * .80, w / 2), (r * .78, w / 2 - .03), (r * .78, -w / 2 + .03), (r * .80, -w / 2)], IRON, r=LY, cls='iron', seg=40, cap=False)
    m.lathe([(r * .66, -.055), (r * .81, -.055), (r * .81, .055), (r * .66, .055), (r * .645, .03), (r * .645, -.03), (r * .66, -.055)], RED, r=LY, seg=40, cap=False)
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        m.box((r * .56, .075, r * .115), RED, (math.cos(a) * r * .42, 0, math.sin(a) * r * .42), (0, -a, 0), bevel=.022)
    m.cyl(r * .21, .2, RED, r=LY, bevel=.03, seg=20).cyl(r * .12, .27, BRASS, r=LY, cls='metal', bevel=.03, seg=16)
    if counter:
        for i in range(-3, 4):
            a = math.pi + i * .16
            m.box((r * .16, .085, r * .17), REDD, (math.cos(a) * r * .60, 0, math.sin(a) * r * .60), (0, -a, 0), bevel=.02)
        m.cyl(.075, .34, BRASS, (r * .44, -.06, 0), LY, 'metal', seg=14)
    return m.build(dist=.4, strength=.7)


def frame(m, L, w=1.62, color=DARK):
    """Underframe with axle boxes, leaf springs, truss rods, couplers."""
    for y in (-.66, .66):
        m.box((L, .13, .24), color, (0, y, .82), bevel=.025, cls='iron')
        m.tube([(-L / 2 + .3, y * 1.06, .74), (-L / 2 + .8, y * 1.06, .5), (L / 2 - .8, y * 1.06, .5), (L / 2 - .3, y * 1.06, .74)], .022, IRON, 'iron', 6)
    for x in (-L / 2, L / 2):
        m.box((.14, w, .26), REDD, (x, 0, .84), bevel=.03)
        s = 1 if x > 0 else -1
        m.box((.34, .13, .13), IRON, (x + s * .2, 0, .74), bevel=.03, cls='iron')
        m.torus(.1, .035, IRON, (x + s * .4, 0, .74), (0, 0, 0), 'iron', 16, 6)
        for y in (-.58, .58):
            m.cyl(.055, .24, IRON, (x + s * .13, y, .84), LX, 'iron', seg=12).cyl(.12, .06, RED, (x + s * .27, y, .84), LX, seg=18)


def bogie(m, xs, r=.42):
    for x in xs:
        m.cyl(.055, 1.8, IRON, (x, 0, r + .02), LY, 'iron', seg=10)
        for y in (-.76, .76):
            m.box((.24, .12, .3), IRON, (x, y * 1.0, r + .06), bevel=.04, cls='iron')
            for k in range(3):
                m.box((.62 - k * .15, .1, .035), DARK, (x, y, r + .27 + k * .036), bevel=.01, cls='iron')


# ---------------------------------------------------------------- locomotive
def loco():
    m = Model('loco')
    for y in (-.6, .6):
        m.box((5.0, .14, .32), REDD, (0, y, .8), bevel=.03)
    m.box((5.05, 1.9, .09), DARK, (0, 0, 1.02), bevel=.03, cls='iron')
    for y in (-.94, .94):
        m.tube([(-2.5, y, 1.06), (2.45, y, 1.06)], .038, BRASS, 'metal', 10)
        rivets(m, [(-2.3 + i * .3, y * 1.005, .985) for i in range(16)], .022)
    # boiler, slightly bulging like a toy
    X0 = -.72
    m.lathe([(.80, 0), (.83, .05), (.845, .5), (.85, 1.2), (.845, 1.9), (.83, 2.35), (.80, 2.4)], TEAL, (X0, 0, 1.9), LX, seg=48)
    m.lathe([(.80, 0), (.875, .02), (.89, .06), (.89, .62), (.875, .68), (.80, .7)], DARK, (1.66, 0, 1.9), LX, 'iron', 48)
    m.lathe([(.875, 0), (.89, .03), (.89, .09), (.80, .13), (.70, .15), (.69, .19), (.60, .24), (.40, .30), (.18, .335), (0, .34)], RED, (2.36, 0, 1.9), LX, seg=48)
    m.torus(.70, .03, BRASS, (2.51, 0, 1.9), LX, seg=40)
    m.lathe([(.17, 0), (.18, .03), (.12, .07), (.1, .12), (.05, .16), (0, .17)], BRASS, (2.68, 0, 1.9), LX, 'metal', 24)
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        m.box((.05, .5, .06), BRASS, (2.63, math.cos(a) * .27, 1.9 + math.sin(a) * .27), (-a * 0 + a, 0, 0), 'metal', .015)
    rivets(m, [(2.44, math.cos(a) * .815, 1.9 + math.sin(a) * .815) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)], .028)
    for y in (.42, -.42):
        m.box((.05, .1, .13), BRASS, (2.55, .67, 1.9 + y), cls='metal', bevel=.015)
    for x in (-.55, .18, .92, 1.6):
        m.torus(.855, .034, BRASS, (x, 0, 1.9), LX, seg=48, s=(1, 1, 1.5))
    rivets(m, [(1.75, math.cos(a) * .895, 1.9 + math.sin(a) * .895) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], .02, IRON, 'iron')
    rivets(m, [(2.25, math.cos(a) * .895, 1.9 + math.sin(a) * .895) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)], .02, IRON, 'iron')
    m.box((.78, 1.1, .5), DARK, (1.98, 0, 1.22), bevel=.06, cls='iron')
    # chimney: flared, riveted crown
    m.lathe([(.44, 0), (.42, .05), (.32, .12), (.27, .2), (.255, .5), (.28, .62), (.31, .66)], DARK, (1.98, 0, 2.70), cls='iron', seg=36)
    m.lathe([(.30, 0), (.33, .02), (.40, .18), (.53, .40), (.60, .56), (.61, .60), (.56, .62), (.52, .60), (.40, .3), (.2, .16)], RED, (1.98, 0, 3.34), seg=40, cap=False)
    m.torus(.60, .055, BRASS, (1.98, 0, 3.94), seg=40, sub=10).torus(.32, .04, BRASS, (1.98, 0, 3.36), seg=32)
    m.cyl(.42, .02, '#0a0710', (1.98, 0, 3.66), cls='matte')
    # sand dome, steam dome
    m.lathe([(.44, 0), (.40, .06), (.35, .12), (.345, .34), (.35, .36), (.33, .42), (.26, .52), (.14, .58), (.0, .60)], TEALD, (1.12, 0, 2.68), seg=36)
    m.torus(.352, .028, BRASS, (1.12, 0, 3.02), seg=32).ball(.06, BRASS, (1.12, 0, 3.30), cls='metal', seg=14)
    m.lathe([(.50, 0), (.45, .06), (.40, .13), (.395, .36), (.38, .50), (.31, .64), (.18, .73), (0, .76)], BRASS, (.16, 0, 2.66), cls='metal', seg=36)
    m.torus(.40, .025, REDD, (.16, 0, 2.86), cls='paint', seg=32)
    # bell in a yoke
    for y in (-.2, .2):
        m.tube([(.66, y * 1.3, 2.68), (.66, y * 1.3, 2.95), (.66, y, 3.12)], .028, IRON, 'iron', 8)
    m.tube([(.66, -.22, 3.12), (.66, .22, 3.12)], .024, IRON, 'iron', 8)
    m.lathe([(.17, 0), (.165, .02), (.12, .08), (.1, .18), (.06, .24), (0, .25)], BRASS, (.66, 0, 2.86), cls='metal', seg=24)
    # whistle, safety valves
    for y in (-.12, .12):
        m.cyl(.045, .2, BRASS, (-.38, y, 2.83), cls='metal', seg=12).cyl(.065, .05, BRASS, (-.38, y, 2.95), cls='metal', seg=12)
    # pipework and handrail
    for y in (-1, 1):
        m.tube([(-.72, y * .9, 2.30), (.5, y * .92, 2.28), (1.7, y * .92, 2.28), (2.2, y * .86, 2.24), (2.38, y * .62, 2.62), (2.4, 0, 2.86)], .026, BRASS, 'metal', 8)
        for x in (-.4, .5, 1.4):
            m.ball(.045, BRASS, (x, y * .9, 2.28), cls='metal', seg=10)
        m.tube([(1.55, y * .55, 2.62), (1.7, y * .86, 2.3), (1.75, y * .97, 1.8), (1.95, y * .98, 1.35), (2.0, y * .98, 1.1)], .062, '#c06a35', 'metal', 12)
        # cylinder block and piston
        m.cyl(.27, .72, TEALD, (2.02, y * .98, .80), LX, bevel=.03, seg=30)
        for dx in (-.38, .38):
            m.cyl(.30, .07, BRASS, (2.02 + dx, y * .98, .80), LX, 'metal', seg=30)
        m.box((.62, .3, .22), DARK, (2.02, y * .98, 1.0), bevel=.05, cls='iron')
        m.cyl(.035, .9, '#d9d4e6', (1.30, y * 1.0, .80), LX, 'metal', seg=12)
        # splashers over the driving wheels
        for cx in (-1.45, -.02):
            b = []
            for k in range(15):
                a = math.pi * (.06 + .88 * k / 14)
                b.append((cx + math.cos(a) * .80, .74 + math.sin(a) * .80))
            for (x1, z1), (x2, z2) in zip(b, b[1:]):
                if min(z1, z2) > 1.02:
                    m.box((math.hypot(x2 - x1, z2 - z1) + .03, .3, .06), TEAL, ((x1 + x2) / 2, y * .84, (z1 + z2) / 2), (0, -math.atan2(z2 - z1, x2 - x1), 0), bevel=.015)
        m.box((1.0, .14, .06), WOODD, (-.75, y * 1.0, 1.06), cls='wood', uv='x')
        m.box((.36, .22, .05), IRON, (-2.0, y * 1.02, .52), cls='iron').tube([(-2.14, y * 1.05, 1.0), (-2.14, y * 1.05, .52)], .025, IRON, 'iron', 6).tube([(-1.86, y * 1.05, 1.0), (-1.86, y * 1.05, .52)], .025, IRON, 'iron', 6)
    # cab
    m.box((1.62, 1.78, .1), WOODD, (-1.62, 0, 1.12), cls='wood', uv='x')
    for y in (-.88, .88):
        m.box((1.56, .1, .92), RED, (-1.62, y, 1.58), bevel=.035)
        m.box((1.2, .04, .56), REDD, (-1.62, y * 1.055, 1.56), bevel=.03)
        for s in ((1.28, .035, .035, 0, .30), (1.28, .035, .035, 0, -.30)):
            m.box(s[:3], BRASS, (-1.62 + s[3], y * 1.08, 1.56 + s[4]), cls='metal', bevel=.012)
        for dx in (-.64, .64):
            m.box((.035, .035, .64), BRASS, (-1.62 + dx, y * 1.08, 1.56), cls='metal', bevel=.012)
        m.box((1.66, .17, .09), BRASS, (-1.62, y, 2.07), cls='metal', bevel=.03)
        for x in (-2.34, -.92):
            m.box((.15, .13, 1.12), CREAM, (x, y, 2.62), bevel=.035)
        m.box((1.5, .1, .16), CREAM, (-1.62, y, 3.14), bevel=.03)
    m.box((.1, 1.72, 1.0), RED, (-.86, 0, 1.6), bevel=.03)
    m.box((.09, .32, 1.1), CREAM, (-.87, 0, 2.62), bevel=.03).box((.1, 1.72, .22), CREAM, (-.87, 0, 3.1), bevel=.03)
    for y in (-.47, .47):
        m.box((.05, .5, .72), '#bfe9f2', (-.87, y, 2.6), cls='glass', bevel=.01)
        m.torus(.27, .03, BRASS, (-.80, y, 2.66), LX, seg=24)
    # backhead: firebox and gauges
    m.cyl(.5, .1, DARK, (-.95, 0, 1.75), LX, 'iron', seg=24).box((.05, .42, .3), '#ff8a2a', (-1.02, 0, 1.52), cls='glow', bevel=.06)
    for y, z in ((-.24, 2.08), (0, 2.16), (.24, 2.08)):
        m.cyl(.095, .06, BRASS, (-1.02, y, z), LX, 'metal', seg=18).cyl(.075, .07, '#fff8e4', (-1.02, y, z), LX, 'matte', seg=18)
    # roof: curved shell with ribs
    R = 1.75
    for i in range(9):
        a = (i - 4) * .155
        m.box((2.2, .30, .10), TEALD, (-1.62, math.sin(a) * R, 1.78 + math.cos(a) * R), (-a, 0, 0), bevel=.02)
    for x in (-2.72, -.52):
        for i in range(9):
            a = (i - 4) * .155
            m.box((.09, .30, .15), BRASS, (x, math.sin(a) * R, 1.78 + math.cos(a) * R), (-a, 0, 0), 'metal', .03)
    m.lathe([(.2, 0), (.19, .1), (.27, .14), (.25, .2), (0, .28)], RED, (-1.7, 0, 3.55), seg=24)
    # headlamp
    m.box((.3, .4, .1), IRON, (2.28, 0, 2.82), cls='iron').lathe([(.17, 0), (.24, .06), (.27, .16), (.29, .4), (.32, .44), (.31, .5), (.27, .5), (.25, .42)], BRASS, (2.1, 0, 3.12), LX, 'metal', 32, cap=False)
    m.lathe([(0, 0), (.25, .0), (.24, .04), (.15, .08), (0, .1)], '#fff2b0', (2.53, 0, 3.12), LX, 'glow', 28)
    m.lathe([(.1, 0), (.12, .05), (.06, .12), (0, .14)], BRASS, (2.3, 0, 3.38), cls='metal', seg=18)
    # cowcatcher: curved slats on a frame
    for i in range(-5, 6):
        t = i / 5
        top = (2.72, t * .62, .92)
        bot = (3.55 - abs(t) ** 1.3 * .62, t * .98, .24)
        mid = ((top[0] * .6 + bot[0] * .4) - .02, (top[1] + bot[1]) / 2, .52)
        m.tube([top, mid, bot], [.05, .052, .058], RED if i % 2 else CREAM, 'paint', 10)
    m.tube([(3.55 - abs(t) ** 1.3 * .62, t * .98, .22) for t in np.linspace(-1.04, 1.04, 15)], .062, BRASS, 'metal', 10)
    m.box((.16, 1.86, .24), REDD, (2.66, 0, .92), bevel=.04).box((.3, .16, .14), IRON, (2.86, 0, 1.0), cls='iron')
    # flags
    for y in (-.72, .72):
        m.tube([(2.62, y, 1.02), (2.72, y * 1.04, 1.72)], .018, BRASS, 'metal', 6)
    # rear coupler
    m.box((.34, .13, .13), IRON, (-2.66, 0, .74), cls='iron').torus(.1, .035, IRON, (-2.86, 0, .74), cls='iron', seg=16)
    return m.build(dist=1.0, samples=24)


def rod():
    m = Model('rod')
    m.box((1.43, .06, .15), '#d9d4e6', (0, 0, 0), cls='metal', bevel=.025).box((1.1, .075, .06), RED, (0, 0, 0), bevel=.015)
    for x in (-.715, .715):
        m.cyl(.13, .1, '#d9d4e6', (x, 0, 0), LY, 'metal', seg=20).cyl(.06, .16, BRASS, (x, 0, 0), LY, 'metal', seg=14)
    return m.build(dist=.3)


def mainrod():
    m = Model('mainrod')  # pivots at the crank pin (origin), other end at +x 1.35
    m.box((1.35, .055, .11), '#d9d4e6', (.675, 0, 0), cls='metal', bevel=.02)
    m.cyl(.12, .1, '#d9d4e6', (0, 0, 0), LY, 'metal', seg=20).cyl(.055, .15, BRASS, (0, 0, 0), LY, 'metal', seg=14).box((.22, .14, .22), IRON, (1.35, 0, 0), cls='iron', bevel=.04)
    return m.build(dist=.3)


def coal(m, box, n, seed=0):
    rnd = random.Random(seed)
    for i in range(n):
        s = rnd.uniform(.15, .27)
        x, y = rnd.uniform(-box[0], box[0]), rnd.uniform(-box[1], box[1])
        z = box[2] + .34 * (1 - (x / box[0]) ** 2) * (1 - .6 * (y / box[1]) ** 2) + rnd.uniform(-.06, .06)
        m.rock((s, s * .9, s * .8), '#262235', '#59557a', (x, y, z), (rnd.random() * 3, rnd.random() * 3, 0), 12, .06, seed=i + seed)


def tender():
    m = Model('tender')
    frame(m, 3.0); bogie(m, (-.9, .9))
    m.box((2.95, 1.72, .1), DARK, (0, 0, 1.0), cls='iron')
    for y in (-.84, .84):
        m.box((2.85, .1, .95), TEAL, (0, y, 1.5), bevel=.04)
        m.box((2.0, .04, .42), CREAM, (0, y * 1.055, 1.5), bevel=.04)
        for z in (1.27, 1.73):
            m.box((2.1, .035, .035), BRASS, (0, y * 1.08, z), cls='metal', bevel=.012)
        for x in (-1.05, 1.05):
            m.box((.035, .035, .5), BRASS, (x, y * 1.08, 1.5), cls='metal', bevel=.012)
        m.tube([(-1.45, y, 2.02), (1.45, y, 2.02)], .05, BRASS, 'metal', 10)
        rivets(m, [(x, y * 1.06, z) for x in np.linspace(-1.33, 1.33, 12) for z in (1.1, 1.92)], .02)
        # paw print crest
        m.cyl(.1, .03, TEALD, (0, y * 1.09, 1.45), LY, s=(1.15, 1, 1), seg=20)
        for dx, dz in ((-.14, .1), (-.05, .17), (.05, .17), (.14, .1)):
            m.cyl(.038, .03, TEALD, (dx, y * 1.09, 1.45 + dz * .85), LY, seg=12)
    for x in (-1.42, 1.42):
        m.box((.1, 1.72, .95), TEAL, (x, 0, 1.5), bevel=.04)
    m.box((2.75, 1.6, .5), '#1c1828', (0, 0, 1.5), cls='matte')
    coal(m, (1.2, .66, 1.85), 46)
    m.box((.1, .5, .04), IRON, (-1.55, .5, 1.5), (0, 0, .2), 'iron').tube([(-1.3, .55, 1.9), (-1.15, .5, 2.75)], .03, WOODL, 'wood', 8)
    return m.build(dist=.8)


def crate(m, s, p, rz=0, color=WOODL):
    M = Matrix.Translation(Vector(p)) @ Matrix.Rotation(rz, 4, 'Z')
    sub = Model('tmp')
    h = s / 2
    n = 4
    sub.box((s * .94, s * .94, s * .94), WOODD, (0, 0, h), cls='wood', uv='x', bevel=.01)
    for k in range(n):
        z = s * (k + .5) / n
        for y in (-h, h):
            sub.plank((s * .98, .05, s / n - .02), color, (0, y, z))
            sub.plank((.05, s * .98, s / n - .02), color, (y, 0, z))
        sub.plank((s * .98, s / n - .02, .05), color, (0, -h + z, s))
    w = s * .15
    for y in (-h - .035, h + .035):
        for z in (w / 2, s - w / 2):
            sub.plank((s + .1, .06, w), tint(color, .72), (0, y, z)); sub.plank((.06, s + .1, w), tint(color, .72), (y, 0, z))
        for x in (-h + w / 2, h - w / 2):
            sub.plank((w, .062, s - w * 2), tint(color, .72), (x, y, h)); sub.plank((.062, w, s - w * 2), tint(color, .72), (y, x, h))
        sub.plank((s * .98, .05, w * .9), tint(color, .8), (0, y, h), (0, .72 if y < 0 else -.72, 0))
    for c, b in sub.bms.items():
        dst = m.bm(c); b.transform(M)
        tmp = bpy.data.meshes.new('t'); b.to_mesh(tmp); b.free(); dst.from_mesh(tmp); bpy.data.meshes.remove(tmp)


def barrel(m, p, r=.36, h=.95, color=WOOD, hoop=IRON, rot=(0, 0, 0)):
    M = xf(p, rot)
    sub = Model('t')
    prof = [(r * .8, 0), (r * .84, .02), (r * .93, h * .2), (r, h * .5), (r * .93, h * .8), (r * .84, h - .02), (r * .8, h), (r * .74, h), (r * .74, h - .06), (0, h - .06)]
    def fn(co, n, k=12):
        a = (math.atan2(co.y, co.x) / (2 * math.pi) * k) % 1
        return tint(color, .8 + .28 * ((math.floor(math.atan2(co.y, co.x) / (2 * math.pi) * k) * 37 % 7) / 7))
    b = Model('q'); b.lathe(prof, color, seg=24, cls='wood', uv='z')
    sub = b
    for z in (.1, .3, .7, .9):
        q = 1 - abs(z - .5) ** 2 * .75
        sub.torus(r * q + .005, .022, hoop, (0, 0, h * z), cls='iron', seg=28, s=(1, 1, 1.7))
    for c, bb in sub.bms.items():
        dst = m.bm(c); bb.transform(M)
        tmp = bpy.data.meshes.new('t'); bb.to_mesh(tmp); bb.free(); dst.from_mesh(tmp); bpy.data.meshes.remove(tmp)


def flat(m, L):
    n = int(L / .24)
    for i in range(n):
        m.plank((L / n - .015, 1.84, .1), WOOD, (-L / 2 + L * (i + .5) / n, 0, 1.02))


def crates():
    m = Model('cargo')
    frame(m, 3.6); bogie(m, (-1.1, 1.1)); flat(m, 3.55)
    for y in (-.88, .88):
        for z in (1.2, 1.42):
            m.plank((3.55, .07, .19), WOODL, (0, y, z))
        for x in (-1.6, -.55, .55, 1.6):
            m.box((.1, .1, .5), IRON, (x, y * 1.05, 1.3), cls='iron', bevel=.02)
    crate(m, 1.0, (-1.12, .05, 1.08), .06); crate(m, 1.0, (.02, -.12, 1.08), -.05, '#d89a55'); crate(m, .78, (1.22, .2, 1.08), .06); crate(m, .8, (-1.0, .1, 2.13), .3, '#d08a48')
    barrel(m, (.84, -.54, 1.08), .27, .70)
    # sack and lantern
    for x, y, s in ((.12, .02, 1), (.42, -.2, .8)):
        m.ball(.3 * s, '#dcc08a', (x, y, 2.28 * 1 - (1 - s) * .1), s=(1.1, .9, .95), cls='matte', seg=18).ball(.09 * s, '#b8955a', (x, y, 2.28 + .3 * s), cls='matte', seg=10)
    m.tube([(-1.75, -.86, 1.5), (-1.3, -.88, 2.2), (-.3, -.85, 2.28), (.9, -.5, 2.0), (1.75, .1, 1.45)], .022, '#d8c79a', 'matte', 6)
    return m.build(dist=.8)


def coach():
    m = Model('coach')
    frame(m, 4.5); bogie(m, (-1.5, 1.5))
    m.box((4.45, 1.78, .12), DARK, (0, 0, 1.0), cls='iron')
    for y in (-.86, .86):
        for i in range(11):  # tongue and groove lower panel
            m.box((.385, .09, .72), RED if i % 2 else tint(RED, .9), (-1.95 + i * .39, y, 1.42), bevel=.02)
        m.box((4.4, .15, .08), BRASS, (0, y, 1.81), cls='metal', bevel=.03).box((4.4, .13, .1), REDD, (0, y, 1.09), bevel=.03)
        m.box((4.36, .13, .3), CREAM, (0, y, 2.80), bevel=.03)
        for x in (-2.05, -.7, .7, 2.05):
            m.box((.34 if abs(x) < 1 else .3, .1, .95), CREAM, (x, y, 2.3), bevel=.03)
        for x in (-1.38, 0, 1.38):
            for dx in (-.5, .5):
                m.box((.08, .16, .86), WOODL, (x + dx, y, 2.25), cls='wood', uv='z', bevel=.025)
            for z in (1.86, 2.66):
                m.box((1.12, .2 if z < 2 else .16, .08), WOODL, (x, y * (1.03 if z < 2 else 1), z), cls='wood', uv='x', bevel=.025)
            # gathered curtains
            for s in (-1, 1):
                for k in range(4):
                    m.box((.075, .07, .72 - k * .03), '#e9b94a' if k % 2 else '#d99a2e', (x + s * (.42 - k * .066), y * .93, 2.27 + k * .012), (0, s * k * .035, 0), 'matte', .03)
            m.box((1.0, .09, .13), '#e9b94a', (x, y * .93, 2.58), cls='matte', bevel=.04)
        for x in (-.7, .7):  # carriage lamps
            m.cyl(.06, .2, BRASS, (x, y * 1.13, 2.28), cls='metal', seg=12).ball(.085, '#ffe08a', (x, y * 1.13, 2.36), cls='glow', seg=12).lathe([(.1, 0), (.06, .08), (0, .1)], BRASS, (x, y * 1.13, 2.42), cls='metal', seg=14)
    for x in (-2.16, 2.16):
        m.box((.1, 1.72, 1.85), CREAM, (x, 0, 1.92), bevel=.03).box((.06, .66, 1.4), REDD, (x * 1.025, 0, 1.78), bevel=.03)
    m.box((4.2, 1.6, .06), '#3a2230', (0, 0, 1.12), cls='wood', uv='x').box((4.2, .06, 1.6), '#33202c', (0, .28, 1.95), cls='matte')
    # roof with clerestory
    R = 2.2
    for i in range(11):
        a = (i - 5) * .1
        m.box((4.85, .245, .1), TEALD, (0, math.sin(a) * R, .94 + math.cos(a) * R), (-a, 0, 0), bevel=.02)
    for x in (-2.42, 2.42):
        for i in range(11):
            a = (i - 5) * .1
            m.box((.08, .245, .15), BRASS, (x, math.sin(a) * R, .94 + math.cos(a) * R), (-a, 0, 0), 'metal', .03)
    m.box((3.9, .72, .3), CREAM, (0, 0, 3.25), bevel=.03)
    for y in (-.37, .37):
        for x in np.linspace(-1.6, 1.6, 7):
            m.box((.34, .03, .15), '#ffd98a', (x, y, 3.27), cls='glow', bevel=.02)
    m.box((4.1, .98, .1), TEAL, (0, 0, 3.45), bevel=.05).box((3.7, .5, .08), TEAL, (0, 0, 3.52), bevel=.04)
    for x in (-1.2, 1.2):
        m.lathe([(.12, 0), (.11, .1), (.17, .13), (.15, .18), (0, .23)], RED, (x, 0, 3.54), seg=18)
    return m.build(dist=.9)


def gunwagon():
    m = Model('gunwagon')
    frame(m, 3.6); bogie(m, (-1.1, 1.1)); flat(m, 3.55)
    rnd = random.Random(3)
    def sack(x, y, z, rz):
        V, F, C = organic([('s', (0, 0, 0), (.29, .17, .12), '#d9b26c', .05), ('s', (-.2, 0, 0), (.13, .15, .1), '#d2a75f', .05), ('s', (.2, 0, 0), (.13, .15, .1), '#d2a75f', .05), ('s', (-.31, 0, .01), (.04, .07, .035), '#b98c48', .03), ('s', (.31, 0, .01), (.04, .07, .035), '#b98c48', .03)], .032, tris=330)
        c = rnd.uniform(.88, 1.1)
        m.raw(V, F, [tint(q, c) for q in C], 'matte', xf((x, y, z), (rnd.uniform(-.06, .06), rnd.uniform(-.05, .05), rz + rnd.uniform(-.1, .1))))
    for lv in range(2):
        for i in range(6 - lv):
            for y in (-.76, .76):
                if lv == 1 and y < 0 and 1 < i < 4:
                    continue
                sack(-1.42 + i * .57 + lv * .28, y, 1.19 + lv * .2, 0)
        for y in (-.35, .2):
            sack(-1.6, y, 1.19 + lv * .2, 1.57); 
    # shot pile
    for x, y, z in ((1.25, .3, 1.2), (1.5, .3, 1.2), (1.38, .08, 1.2), (1.38, .24, 1.4)):
        m.ball(.135, '#2b2738', (x, y, z), cls='iron', seg=16)
    m.cyl(.6, .1, REDD, (0, 0, 1.12), seg=32).torus(.58, .035, BRASS, (0, 0, 1.17), seg=36)
    return m.build(dist=.7)


def cannon():
    m = Model('cannon')  # barrel along +x, pivot at trunnions
    m.lathe([(0, -.86), (.09, -.85), (.1, -.78), (.06, -.73), (.2, -.70), (.33, -.66), (.36, -.55), (.35, -.40), (.33, -.38), (.31, .1), (.29, .14), (.255, .8), (.25, .98), (.27, 1.02), (.33, 1.1), (.335, 1.17), (.29, 1.22), (.17, 1.22), (.16, 1.1), (.15, .6)], '#37324a', r=LX, cls='iron', seg=36, cap=False)
    for z, r in ((-.39, .36), (.12, .325), (.99, .285)):
        m.torus(r, .03, BRASS, (z, 0, 0), LX, seg=32)
    m.cyl(.08, .84, IRON, r=LY, cls='iron', seg=14).tube([(-.45, 0, .34), (-.47, 0, .46), (-.56, 0, .52)], .022, '#e8d3a0', 'matte', 6)
    return m.build(dist=.5)


def carriage():
    m = Model('carriage')
    for y in (-.36, .36):
        m.box((1.05, .12, .42), RED, (-.12, y, .26), bevel=.05).box((.42, .13, .3), RED, (.02, y, .55), bevel=.06)
        for x in (-.42, .28):
            m.cyl(.17, .1, WOODL, (x, y * 1.32, .17), LY, 'wood', seg=20, uv='x').cyl(.06, .14, BRASS, (x, y * 1.32, .17), LY, 'metal', seg=12)
    m.box((.8, .64, .1), WOODD, (-.12, 0, .22), cls='wood', uv='x')
    return m.build(dist=.5)


def caboose():
    m = Model('caboose')
    frame(m, 3.6); bogie(m, (-1.05, 1.05)); flat(m, 3.6)
    for y in (-.78, .78):
        for i in range(8):
            m.plank((.325, .08, 1.45), '#c9322a', (.95 - i * .33 + .28, y, 1.80), vary=.09)
        for x in (.78, -.42):
            m.box((.66, .1, .62), CREAM, (x, y * 1.04, 2.0), bevel=.03).box((.5, .12, .46), '#ffcf6a', (x, y * 1.05, 2.0), cls='glow', bevel=.02)
            m.box((.03, .14, .5), CREAM, (x, y * 1.05, 2.0), bevel=.01).box((.54, .14, .03), CREAM, (x, y * 1.05, 2.0), bevel=.01).box((.8, .2, .07), WOODL, (x, y * 1.08, 1.66), cls='wood', uv='x')
        m.box((2.7, .1, .1), BRASS, (.08, y * 1.04, 1.16), cls='metal')
    for x in (1.42, -1.25):
        m.box((.09, 1.56, 1.45), '#b52a24', (x, 0, 1.8), bevel=.03)
    m.box((.06, .56, 1.2), WOODD, (-1.31, 0, 1.68), cls='wood', uv='z').ball(.045, BRASS, (-1.36, -.19, 1.68), cls='metal', seg=10)
    R = 2.1
    for i in range(10):
        a = (i - 4.5) * .1
        m.box((3.7, .235, .1), DARK, (-.02, math.sin(a) * R, .68 + math.cos(a) * R), (-a, 0, 0), 'iron', .02)
    m.box((1.2, 1.15, .5), TEAL, (.35, 0, 2.98), bevel=.05).box((1.42, 1.35, .1), DARK, (.35, 0, 3.27), cls='iron', bevel=.04)
    for y in (-.59, .59):
        for x in (.05, .65):
            m.box((.4, .03, .24), '#ffcf6a', (x, y, 3.02), cls='glow', bevel=.02)
    m.cyl(.09, .7, DARK, (1.12, .3, 2.95), cls='iron', seg=16).lathe([(.17, 0), (.1, .1), (0, .12)], DARK, (1.12, .3, 3.3), cls='iron', seg=16)
    for y in (-.82, .82):
        for x in (-1.72, -1.38):
            m.cyl(.035, .72, BRASS, (x, y, 1.42), cls='metal', seg=8)
        m.tube([(-1.72, y, 1.78), (-1.28, y, 1.78)], .035, BRASS, 'metal', 8)
        m.cyl(.03, 1.5, IRON, (-1.72, y, 1.85), cls='iron', seg=8)
        m.ball(.1, '#ff5a48', (-1.78, y, 2.3), cls='glow', seg=12)
    m.tube([(-1.72, -.82, 1.5), (-1.72, .82, 1.5)], .025, BRASS, 'metal', 8)
    return m.build(dist=.8)


if __name__ == '__main__':
    import time
    roots = []
    t = time.time()
    for fn in (loco, rod, mainrod, tender, crates, coach, gunwagon, cannon, carriage, caboose):
        roots.append(fn()); print(fn.__name__, round(time.time() - t, 1), flush=True)
    roots += [wheel('wheelBig', .68, 12, True), wheel('wheelSmall', .42, 8)]
    print('tris', sum(len(o.data.loop_triangles) if o.data.loop_triangles else (o.data.calc_loop_triangles() or len(o.data.loop_triangles)) for o in bpy.data.objects if o.type == 'MESH'))
    pack(OUT, roots)
    if '--preview' in sys.argv:
        pos = dict(loco=0, tender=-4.7, cargo=-8.8, coach=-13.6, gunwagon=-18.4, caboose=-22.7)
        for r in roots:
            if r.name in pos: r.location.x = pos[r.name]
            else: r.hide_render = True; [setattr(c, 'hide_render', True) for c in r.children]
        def inst(name, at):
            for c in bpy.data.objects[name].children:
                o = c.copy(); o.parent = None; o.location = at; o.hide_render = False; bpy.context.scene.collection.objects.link(o)
        for y in (-.86, .86):
            for x in (-1.45, -.02): inst('wheelBig', (x, y, .74))
            for x in (1.3, 2.35): inst('wheelSmall', (x, y * .8, .46))
            for n, xs in (('tender', (-.9, .9)), ('cargo', (-1.1, 1.1)), ('coach', (-1.5, 1.5)), ('gunwagon', (-1.1, 1.1)), ('caboose', (-1.05, 1.05))):
                for x in xs: inst('wheelSmall', (pos[n] + x, y, .48))
        inst('rod', (-.735, -1.02, .74)); inst('cannon', (-18.4, 0, 1.85)); inst('carriage', (-18.4, 0, 1.17))
        preview('/tmp/pv/t1.png', (-.6, 0, 1.9), (6.5, -9, 4), lens=48)
        preview('/tmp/pv/t2.png', (-13, 0, 1.6), (-8, -20, 6), (1280, 460), 50)
