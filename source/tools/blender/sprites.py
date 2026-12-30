"""Volumetric clouds rendered with Cycles, plus the tiling textures and lit smoke puffs."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../visual/textures/')
os.makedirs(OUT, exist_ok=True)


def tile_noise(n, freq, seed):
    rs = np.random.RandomState(seed); g = rs.rand(freq, freq)
    y, x = np.mgrid[0:n, 0:n] / n * freq
    xi, yi = x.astype(int), y.astype(int); f = lambda t: t * t * t * (t * (t * 6 - 15) + 10); u, v = f(x - xi), f(y - yi)
    G = lambda a, b: g[b % freq, a % freq]
    return (G(xi, yi) * (1 - u) + G(xi + 1, yi) * u) * (1 - v) + (G(xi, yi + 1) * (1 - u) + G(xi + 1, yi + 1) * u) * v


def fbm(n, f, seed, o=5): return sum(tile_noise(n, f * 2 ** i, seed + i) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o))
norm = lambda a: (a - a.min()) / (a.max() - a.min())


def voronoi(n, k, seed):
    rs = np.random.RandomState(seed); P = (rs.rand(k, k, 2) * .72 + .14)
    y, x = np.mgrid[0:n, 0:n] / n * k
    wx, wy = (fbm(n, 6, seed + 50) - .5) * .5, (fbm(n, 6, seed + 90) - .5) * .5
    x, y = x + wx, y + wy; xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    D = np.full((n, n, 25), 9.); I = np.zeros((n, n, 25)); c = 0
    ids = rs.rand(k, k)
    for a in range(-2, 3):
        for b in range(-2, 3):
            cx, cy = xi + a, yi + b; p = P[cy % k, cx % k]; D[..., c] = np.hypot(cx + p[..., 0] - x, cy + p[..., 1] - y); I[..., c] = ids[cy % k, cx % k]; c += 1
    o = np.argsort(D, -1); d1 = np.take_along_axis(D, o[..., :1], -1)[..., 0]; d2 = np.take_along_axis(D, o[..., 1:2], -1)[..., 0]
    return np.clip((d2 - d1) * 2.2, 0, 1), np.take_along_axis(I, o[..., :1], -1)[..., 0]


def textures():
    n = 512
    e, i = voronoi(n, 7, 3)
    img = np.stack([norm(fbm(n, 4, 1)), e, i, norm(fbm(n, 24, 7, 4))], -1)
    # alpha must survive the browser untouched, so it goes in a second image
    Image.fromarray((img[..., :3] * 255).astype('u1')).save(OUT + 'noise.png', optimize=True)
    # painterly wood: long wandering grain lines and a few knots
    y, x = np.mgrid[0:n, 0:n] / n
    warp = (fbm(n, 3, 11) - .5) * .06
    g = np.zeros((n, n))
    for k, w in ((9, .55), (21, .28), (47, .17)): g += w * (.5 + .5 * np.sin(2 * np.pi * (y * k + warp * k * 1.3 + (tile_noise(n, 4, k) - .5) * 1.1)))
    streak = np.stack([np.roll(tile_noise(n, 64, 5)[r], 0) for r in range(n)]); streak = gaussian_filter(streak, (0, 26), mode='wrap')
    w = norm(np.clip(g, .12, 1) ** .8) * .72 + norm(streak) * .28
    Image.fromarray((np.clip(.40 + w * .6, 0, 1) * 255).astype('u1')).convert('L').save(OUT + 'wood.jpg', quality=84)


def puffs():
    n = 256; S = np.zeros((n * 2, n * 2, 4))
    for q in range(4):
        rs = np.random.RandomState(q + 40); y, x = np.mgrid[1:-1:n * 1j, -1:1:n * 1j]
        x = x + (fbm(n, 5, q + 3) - .5) * .10; y = y + (fbm(n, 5, q + 13) - .5) * .10
        Z = np.full((n, n), -1e3); N = np.zeros((n, n, 3)); N[..., 2] = 1
        balls = [(0, 0, 0, .52)] + [(math.cos(a) * r, math.sin(a) * r, rs.uniform(-.12, .22), rs.uniform(.19, .33)) for a, r in ((i * 2.4 + rs.rand(), rs.uniform(.36, .56)) for i in range(17))]
        for cx, cy, cz, r in balls:
            d2 = r * r - (x - cx) ** 2 - (y - cy) ** 2; z = cz + np.sqrt(np.clip(d2, 0, None)); m = (d2 > 0) & (z > Z)
            Z[m] = z[m]; N[m] = np.stack([(x - cx), (y - cy), np.sqrt(np.clip(d2, 0, None))], -1)[m] / r
        a = gaussian_filter((Z > -100).astype(float), 3.2); a = np.clip((a - .30) / .62, 0, 1)
        N = np.stack([gaussian_filter(N[..., k], 2.6) for k in range(3)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-6
        r0, c0 = (q // 2) * n, (q % 2) * n; S[r0:r0 + n, c0:c0 + n, :3] = N * .5 + .5; S[r0:r0 + n, c0:c0 + n, 3] = a
    # normals and coverage as two opaque halves, side by side
    A = np.repeat(S[..., 3:], 3, -1)
    Image.fromarray((np.concatenate([S[..., :3], A], 1) * 255).astype('u1')).save(OUT + 'puffs.png', optimize=True)


def clouds():
    W, H = 720, 400
    shapes = [
        [(-2.3, 0, 0, 1.0), (-1.2, .1, .55, 1.25), (.1, -.1, 1.0, 1.55), (1.4, .1, .5, 1.25), (2.5, 0, 0, .95), (0, -.6, 0, 1.3), (-3.1, 0, -.25, .6), (3.3, 0, -.3, .6), (.8, -.5, 1.5, .85), (-.7, -.4, 1.45, .9)],
        [(-1.7, 0, .1, 1.05), (-.4, 0, .75, 1.35), (1.0, 0, .3, 1.2), (2.2, 0, -.1, .8), (-2.7, 0, -.25, .65), (.2, -.6, 0, 1.1), (-1.0, -.4, 1.3, .7)],
        [(-3.0, 0, -.1, .8), (-1.9, 0, .25, 1.05), (-.6, 0, .35, 1.0), (.7, 0, .75, 1.3), (2.0, 0, .3, 1.05), (3.1, 0, -.1, .75), (.2, -.5, -.1, 1.0), (1.3, -.3, 1.4, .75), (-1.4, -.4, .9, .6)],
        [(-1.0, 0, 0, .95), (.2, 0, .45, 1.15), (1.4, 0, 0, .85), (-1.9, 0, -.2, .55), (.9, -.4, .85, .65)],
    ]
    rnd = random.Random(1)
    for i, sh in enumerate(shapes):
        reset()
        pr = [('s', (x, y, z), (r, r * .9, r * .92), '#ffffff', .16) for x, y, z, r in sh]
        for x, y, z, r in sh:  # cauliflower detail
            for k in range(11):
                a, b = rnd.uniform(0, 6.28), rnd.uniform(-.1, 1.35); d = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b) * .9, math.sin(b))); q = r * rnd.uniform(.22, .40)
                pr.append(('s', (x + d.x * r * .86, y + d.y * r * .86, z + d.z * r * .82), q, '#ffffff', .07))
        V, F, C = organic(pr, .075, tris=60000, smooth=2)
        V = [(x, y, z if z > -.25 else -.25 + (z + .25) * .42) for x, y, z in V]
        m = Model('cloud'); m.raw(V, F, C); ob = m.build(ao=False, weighted=False).children[0]
        mat = bpy.data.materials.new('vol'); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = 7; pv.inputs['Anisotropy'].default_value = .25; pv.inputs['Color'].default_value = (.985, .985, .99, 1)
        nt.links.new(pv.outputs[0], out.inputs['Volume']); ob.data.materials.clear(); ob.data.materials.append(mat)
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = 48; c.use_denoising = True; c.volume_bounces = 10; c.max_bounces = 14
        sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
        sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.42, .58, .95, 1); bg.inputs[1].default_value = .62
        L = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); L.data.energy = 3.5; L.data.color = (1, .94, .84); L.data.angle = .12; L.rotation_euler = (math.radians(48), math.radians(30), 0); sc.collection.objects.link(L)
        cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 9; cam.location = (0, -20, .85); cam.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
        sc.render.filepath = f'/tmp/pv/cloud{i}.png'; bpy.ops.render.render(write_still=True)
        im = Image.open(sc.render.filepath); im.save(OUT + f'cloud{i}.webp', quality=88)


if __name__ == '__main__':
    textures(); puffs(); clouds()
