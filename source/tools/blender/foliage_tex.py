"""Renders the foliage atlas: real modelled leaves, photographed from above onto a transparent sheet."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sculpt import *
from PIL import Image
from scipy.ndimage import distance_transform_edt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../visual/textures/')
rnd = random.Random(4)


def leaf(m, p, a, L, w, col, bend=.3, shape=.62, z=0, veins=True, seg=12, tilt=0):
    """Broad leaf with a folded midrib, raised veins and an uneven edge."""
    d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); V, F, C = [], [], []; c = np.array(srgb(col)); cur = Vector(p); q = a
    for i in range(seg + 1):
        t = i / seg; ww = w * (math.sin(math.pi * t ** shape) ** .85) * (1 + .05 * math.sin(i * 2.3)); q += bend / seg; d = Vector((math.cos(q), math.sin(q), 0)); s = Vector((-d.y, d.x, 0))
        if i: cur = cur + d * L / seg
        for j, k in enumerate((-1, -.5, 0, .5, 1)):
            h = z + abs(k) * ww * .45 - (abs(k) ** 3) * ww * .35 + math.sin(t * 3.1) * .04 + (.018 * w * math.sin(i * 2.1 + abs(k) * 3) if veins else 0) + k * tilt * ww
            V.append((cur + s * ww * k + Vector((0, 0, h)))[:]); g = (.80 + .25 * t) * (1.18 if j in (1, 3) else .86 if j == 2 else 1.0) * (1.0 if k <= 0 else .90); C.append(tuple(np.clip(c * g, 0, 1)))
    for i in range(seg):
        for j in range(4): k = i * 5 + j; F.append([k, k + 1, k + 6, k + 5])
    m.raw(V, F, C, 'leaf'); return cur


def stem(m, a, b, r, c): m.tube([a, ((Vector(a) + Vector(b)) / 2 + Vector((.01, .01, 0)))[:], b], [r, r * .8, r * .4], c, 'matte', 6)


def sprig(m):  # twig of rounded leaves, base at the bottom
    g = ['#4d8a2c', '#5f9e34', '#74b23e', '#3f7726', '#88c24a']
    stem(m, (0, -.95, -.05), (0, .55, -.02), .022, '#5b4227')
    for i in range(15):
        t = i / 14; y = -.62 + t * 1.18; s = 1 if i % 2 else -1; leaf(m, (0, y, .01 * i), math.pi / 2 - s * (1.15 - t * .55) + rnd.uniform(-.15, .15), .62 - t * .14, .175 - t * .03, rnd.choice(g), -s * .35, z=.012 * i, tilt=rnd.uniform(-.2, .2))
    leaf(m, (0, .50, .2), math.pi / 2 + .1, .48, .14, '#93cc52', .1, z=.2)
    for i in range(6): s = 1 if i % 2 else -1; leaf(m, (0, -.4 + i * .16, -.1), math.pi / 2 - s * 1.35, .72, .17, '#38691f', -s * .3, z=-.12)


def pine(m, snow=False):  # flat spray of needles, base at the bottom
    stem(m, (0, -.98, 0), (0, .90, 0), .024, '#5b3d28')
    g = ['#2f6a4a', '#3c7c54', '#4c8f60', '#26583f']
    def twig(b, a, L):
        e = (b[0] + math.cos(a) * L, b[1] + math.sin(a) * L, .02); stem(m, b, e, .010, '#5b3d28'); n = int(L * 62)
        for i in range(n):
            t = i / n
            for s in (1, -1):
                p = (b[0] + math.cos(a) * L * t, b[1] + math.sin(a) * L * t, .02 + rnd.uniform(-.02, .03)); q = a + s * (.85 - .35 * t) + rnd.uniform(-.12, .12); l = .150 * (1 - .45 * t) * rnd.uniform(.8, 1.15); m.tube([p, (p[0] + math.cos(q) * l, p[1] + math.sin(q) * l, p[2] + .01)], [.0075, .002], rnd.choice(g), 'leaf', 3)
    for i in range(11):
        t = i / 10
        for s in (1, -1): twig((0, -.72 + t * 1.45, 0), math.pi / 2 - s * (1.02 - t * .25), .74 * (1 - t * .72) * (1 if i else .7))
    twig((0, .35, 0), math.pi / 2, .60)
    if snow:
        pr = [E((0, y, .08), (.10, .13, .05), .06) for y in np.linspace(-.5, .7, 7)] + [E((s * x, y + x * .55, .07), (.13 * (1 - y * .3), .075, .045), .05) for s in (1, -1) for y in np.linspace(-.6, .55, 6) for x in (.18, .34 * (1 - y * .35))]
        put(m, carve(pr, .016, 9000, lambda V: rgb('#f4f9ff') * (.92 + .1 * noise3(V, 20))[:, None], disp=lambda P: (noise3(P, 12) - .5) * .06), 'cloth')


def grass(m, cols, n, seed, H=1.75, w=.030, seedy=False):
    r = random.Random(seed)
    for i in range(n):
        x = r.gauss(0, .30); a = math.pi / 2 - x * .75 + r.uniform(-.22, .22); L = H * r.uniform(.5, 1.0) * (1 - abs(x) * .35); c = r.choice(cols); b = (-x * .9 + r.uniform(-.5, .5)) * .9
        V, F, C = [], [], []; p = Vector((x, -.99, i * .004)); q = a
        for k in range(10):
            t = k / 9; ww = w * (1 - t ** 1.6) * r.uniform(.95, 1.05) + .001; s = Vector((-math.sin(q), math.cos(q), 0)); g = .55 + .65 * t
            V += [(p - s * ww)[:], (p + s * ww)[:]]; cc = tint(c, g); C += [tint(cc, 1.1), tint(cc, .86)]; q += b / 9 * (t * 1.6); p = p + Vector((math.cos(q), math.sin(q), 0)) * L / 9
        for k in range(9): F.append([k * 2, k * 2 + 1, k * 2 + 3, k * 2 + 2])
        m.raw(V, F, C, 'leaf')
        if seedy and i % 4 == 0:
            for k in range(9): m.ball(.018, '#e8c878', (p - Vector((math.cos(q), math.sin(q), 0)) * k * .030 + Vector((r.uniform(-.018, .018), 0, .01)))[:], s=(1, 1.7, .6), cls='leaf', seg=6)


def fern(m):
    stem(m, (0, -.98, 0), (0, .95, 0), .016, '#4a6b2a')
    for i in range(26):
        t = i / 25; y = -.72 + t * 1.6; L = .46 * math.sin(math.pi * min(1, .22 + t * .80)) ** .9 + .03
        for s in (1, -1): leaf(m, (0, y, 0), math.pi / 2 - s * (1.25 - t * .4), L, .042 * (1 - t * .3), rnd.choice(['#4a8a35', '#5c9c3e', '#3d7a30']), -s * .25, shape=.8, veins=False, seg=7)


def flowers(m, petals, mid):
    grass(m, ['#5f9a3a', '#4c8430', '#78b048'], 34, 5, 1.0, .026)
    r = random.Random(3)
    for i in range(8):
        x, y = r.uniform(-.62, .62), r.uniform(-.1, .72); stem(m, (x * .4, -.98, 0), (x, y, .1), .012, '#4c7a30')
        for k in range(8): leaf(m, (x, y, .15 + i * .02), k * .785 + i, .135, .040, r.choice(petals), 0, z=.15 + i * .02, veins=False, seg=6)
        m.ball(.045, mid, (x, y, .22 + i * .02), s=(1, 1, .6), cls='leaf', seg=12)


def reeds(m):
    grass(m, ['#5a8a34', '#6c9c3e', '#86ae4c'], 26, 8, 1.95, .030)
    for x, y in ((-.22, .62), (.10, .82), (.34, .50), (-.45, .38)): stem(m, (x * .35, -.98, .1), (x, y, .12), .014, '#7a8a40'); m.tube([(x * .93, y - .30, .14), (x * .97, y - .15, .15), (x, y, .14)], [.040, .048, .038], '#7a4424', 'matte', 12); stem(m, (x, y, .14), (x * 1.03, y + .13, .14), .008, '#c9a45a')


def shoot(fn, path, sun=2.6):
    reset(); m = Model('t'); fn(m); m.build(ao=False); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = False; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 1024; sc.view_settings.view_transform = 'Standard'
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .72
    L = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); L.data.energy = sun; L.data.angle = .3; L.rotation_euler = (.5, -.4, 0); sc.collection.objects.link(L)
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; c.data.ortho_scale = 2; c.location = (0, 0, 5); sc.collection.objects.link(c); sc.camera = c; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


TILES = [('sprig', sprig), ('pine', pine), ('pinesnow', lambda m: pine(m, True)), ('fern', fern), ('grass', lambda m: grass(m, ['#5f9a3a', '#4c8430', '#78b048', '#94c25a'], 58, 1)), ('grass2', lambda m: grass(m, ['#6aa03e', '#4f8a34', '#86b84c'], 46, 2, 1.35, .034)), ('dry', lambda m: grass(m, ['#c99a4a', '#b07f36', '#e0bc6c', '#9c7434'], 50, 3, 1.7, .022, True)), ('flowers', lambda m: flowers(m, ['#fff6f0', '#ffe4ec', '#ffffff'], '#f6b52a')),
         ('reeds', reeds), ('flowers2', lambda m: flowers(m, ['#f28a3a', '#ffb648', '#e8603a'], '#5a2a14'))]
if __name__ == '__main__':
    n = 512; A = np.zeros((n * 3, n * 4, 4), 'f')
    for i, (k, f) in enumerate(TILES):
        shoot(f, f'/tmp/pv/f_{k}.png'); im = np.asarray(Image.open(f'/tmp/pv/f_{k}.png').convert('RGBA').resize((n, n), Image.LANCZOS)).astype('f') / 255
        im[:4] = im[-1:] * 0; im[:, :3, 3] = 0; im[:, -3:, 3] = 0; A[(i // 4) * n:(i // 4 + 1) * n, (i % 4) * n:(i % 4 + 1) * n] = im
    for r in range(3):  # spread leaf colour under the transparent parts, so edges never glow
        for c in range(4):
            t = A[r * n:(r + 1) * n, c * n:(c + 1) * n]
            if t[..., 3].max() == 0: continue
            ix = distance_transform_edt(t[..., 3] < .6, return_distances=False, return_indices=True); t[..., :3] = t[ix[0], ix[1], :3]
    Image.fromarray((A * 255).astype('u1'), 'RGBA').save(OUT + 'foliage.webp', quality=88, method=6, exact=True)
    # rock: tiling height with chips and cracks, stored as normal xy + height
    from sprites import fbm, voronoi, norm
    N = 1024; e1, i1 = voronoi(N, 5, 21); e2, i2 = voronoi(N, 13, 22); f1 = norm(fbm(N, 5, 31, 6)); f2 = norm(fbm(N, 20, 41, 4)); rid = 1 - abs(norm(fbm(N, 4, 51, 5)) * 2 - 1)
    h = f1 * .42 + i1 * .12 + ss(0, .12, e1) * .13 + i2 * .05 + ss(0, .16, e2) * .05 + f2 * .12 + rid ** 3 * -.16; h = norm(h)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 15; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 15
    im = np.stack([np.clip(gx * .5 + .5, 0, 1), np.clip(gy * .5 + .5, 0, 1), h], -1); Image.fromarray((im * 255).astype('u1')).resize((512, 512), Image.LANCZOS).save(OUT + 'rock.webp', quality=90)
