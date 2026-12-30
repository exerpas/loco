import os
"""Small modelling kit on top of Blender's Python API.

A Model collects parts. Every part belongs to a material class (paint, metal,
wood, matte, rock, leaf, glass, glow, fur, ice). At the end each class becomes
one mesh with vertex colours, weighted normals and baked ambient occlusion.
Blender is Z up. The train faces +X and the camera side is -Y.
"""
import math, random
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Euler

CUT = .3  # longest face edge before occlusion is baked
CLASSES = {  # roughness, metalness
    'paint': (.28, .0), 'metal': (.25, 1.), 'iron': (.45, .75), 'wood': (.72, 0), 'matte': (.85, 0),
    'rock': (.9, 0), 'leaf': (.75, 0), 'glass': (.05, 0), 'glow': (.5, 0), 'fur': (.8, 0), 'ice': (.12, 0), 'cloth': (.9, 0), 'card': (.8, 0), 'eye': (.05, 0),
}


def srgb(h):
    if not isinstance(h, str):
        return tuple(h)
    h = h.lstrip('#')
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def tint(c, k):
    return tuple(min(1, max(0, x * k)) for x in srgb(c))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(srgb(a), srgb(b)))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def xf(p=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1)):
    if isinstance(s, (int, float)):
        s = (s, s, s)
    return Matrix.LocRotScale(Vector(p), Euler(r), Vector(s))


class Model:
    def __init__(self, name):
        self.name = name
        self.bms = {}

    def bm(self, cls):
        if cls not in self.bms:
            b = bmesh.new()
            b.loops.layers.float_color.new('Col')
            b.loops.layers.uv.new('UVMap')
            self.bms[cls] = b
        return self.bms[cls]

    def add(self, src, cls, color, m=Matrix(), uv=None, edge=None):
        """Copy bmesh src in. Faces with material_index 1 (bevels) take `edge`."""
        dst = self.bm(cls)
        col, uvl = dst.loops.layers.float_color['Col'], dst.loops.layers.uv['UVMap']
        flip = m.determinant() < 0
        vs = [dst.verts.new(m @ v.co) for v in src.verts]
        src.verts.index_update()
        fn = color if callable(color) else None
        base = None if fn else (*srgb(color), 1)
        ed = (*srgb(edge), 1) if edge else base
        offs = random.random() * 7, random.random() * 7
        for f in src.faces:
            order = [l.vert for l in f.loops]
            if flip:
                order = order[::-1]
            try:
                nf = dst.faces.new([vs[v.index] for v in order])
            except ValueError:
                continue
            nf.smooth = True
            n = f.normal
            for l, v in zip(nf.loops, order):
                l[col] = (*fn(v.co, n), 1) if fn else (ed if f.material_index == 1 else base)
                if uv:  # grain runs along `uv` axis, world scale
                    a = 'xyz'.index(uv)
                    o = [i for i in range(3) if i != a]
                    side = o[1] if abs(n[o[0]]) > abs(n[o[1]]) else o[0]
                    if abs(n[a]) > .8:
                        l[uvl].uv = (v.co[o[0]] * .3 + offs[0], v.co[o[1]] * .3 + offs[1])
                    else:
                        l[uvl].uv = (v.co[a] * .5 + offs[0], v.co[side] * .5 + offs[1])
        src.free()
        return self

    # ---- primitives -------------------------------------------------------
    def box(self, size, color, p=(0, 0, 0), r=(0, 0, 0), cls='paint', bevel=.03, seg=2, uv=None, warp=0, edge=None, taper=None):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            if taper and v.co.z > 0:
                v.co.x *= taper[0]; v.co.y *= taper[1]
            if warp:
                v.co += Vector([random.uniform(-warp, warp) for _ in range(3)])
        if bevel:
            bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(size) * .45), segments=seg, profile=.5, affect='EDGES', material=1)
        # extra cuts keep baked occlusion local instead of smearing across big faces
        for ax in range(3):
            k = int(size[ax] / CUT)
            for i in range(1, k):
                no = [0, 0, 0]; no[ax] = 1; co = [0, 0, 0]; co[ax] = -size[ax] / 2 + size[ax] * i / k
                bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no)
        b.normal_update()
        return self.add(b, cls, color, xf(p, r), uv, edge)

    def plank(self, size, color, p=(0, 0, 0), r=(0, 0, 0), warp=.012, bevel=.025, vary=.13):
        k = 1 + random.uniform(-vary, vary)
        c = tint(color, k)
        return self.box(size, c, p, r, 'wood', bevel, 1, 'xyz'[max(range(3), key=lambda i: size[i])], warp, tint(c, 1.35))

    def lathe(self, prof, color, p=(0, 0, 0), r=(0, 0, 0), cls='paint', seg=32, s=(1, 1, 1), uv=None, cap=True):
        """Profile of (radius, z) or (radius, z, colour). Repeat a point to crease."""
        b = bmesh.new()
        rings, cols = [], []
        for q in prof:
            rad, z = q[0], q[1]
            if rad < 1e-4:
                rings.append([b.verts.new((0, 0, z))])
            else:
                rings.append([b.verts.new((rad * math.cos(a), rad * math.sin(a), z)) for a in (2 * math.pi * i / seg for i in range(seg))])
        for i in range(len(rings) - 1):
            A, B = rings[i], rings[i + 1]
            for j in range(seg):
                k = (j + 1) % seg
                f = [A[j % len(A)], A[k % len(A)], B[k % len(B)], B[j % len(B)]]
                f = list(dict.fromkeys(f))
                if len(f) > 2:
                    b.faces.new(f)
        if cap:
            for R, rev in ((rings[0], True), (rings[-1], False)):
                if len(R) > 2:
                    b.faces.new(R[::-1] if rev else R)
        b.normal_update()
        if sum(f.calc_center_median().xy.dot(f.normal.xy) for f in b.faces) < 0:
            bmesh.ops.reverse_faces(b, faces=b.faces[:])
        if any(len(q) > 2 for q in prof):
            def fn(co, n):
                z = co.z
                best = min(prof, key=lambda q: abs(q[1] - z) + abs(q[0] - co.xy.length))
                return srgb(best[2] if len(best) > 2 else color)
        else:
            fn = color
        return self.add(b, cls, fn, xf(p, r, s), uv)

    def cyl(self, r1, h, color, p=(0, 0, 0), r=(0, 0, 0), cls='paint', r2=None, bevel=.02, seg=24, uv=None, s=(1, 1, 1)):
        r2 = r1 if r2 is None else r2
        bv = min(bevel, r1 * .4, h * .4)
        q = bv * .3
        prof = [(max(r1 - bv, .001), -h / 2), (r1 - q, -h / 2 + q), (r1, -h / 2 + bv), (r2, h / 2 - bv), (r2 - q, h / 2 - q), (max(r2 - bv, .001), h / 2)]
        return self.lathe(prof, color, p, r, cls, seg, s, uv)

    def torus(self, R, t, color, p=(0, 0, 0), r=(0, 0, 0), cls='metal', seg=32, sub=8, s=(1, 1, 1)):
        b = bmesh.new()
        g = [[b.verts.new(((R + t * math.cos(v)) * math.cos(u), (R + t * math.cos(v)) * math.sin(u), t * math.sin(v))) for v in (2 * math.pi * j / sub for j in range(sub))] for u in (2 * math.pi * i / seg for i in range(seg))]
        for i in range(seg):
            for j in range(sub):
                b.faces.new([g[i][j], g[(i + 1) % seg][j], g[(i + 1) % seg][(j + 1) % sub], g[i][(j + 1) % sub]])
        b.normal_update()
        return self.add(b, cls, color, xf(p, r, s))

    def ball(self, rad, color, p=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1), cls='paint', seg=20):
        b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=max(6, seg // 2), radius=rad)
        b.normal_update()
        return self.add(b, cls, color, xf(p, r, s))

    def tube(self, pts, rad, color, cls='metal', seg=10, uv=None, closed=False):
        """Swept tube through pts; rad is a number or one value per point."""
        pts = [Vector(q) for q in pts]
        rads = rad if isinstance(rad, (list, tuple)) else [rad] * len(pts)
        b = bmesh.new()
        t0 = (pts[1] - pts[0]).normalized()
        n = t0.orthogonal().normalized()
        rings = []
        for i, c in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            n = (n - t * n.dot(t)).normalized()
            m = t.cross(n)
            rings.append([b.verts.new(c + (n * math.cos(a) + m * math.sin(a)) * rads[i]) for a in (2 * math.pi * k / seg for k in range(seg))])
        for A, B in zip(rings, rings[1:]):
            for k in range(seg):
                b.faces.new([A[k], A[(k + 1) % seg], B[(k + 1) % seg], B[k]])
        b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
        b.normal_update()
        return self.add(b, cls, color, Matrix(), uv)

    def rock(self, size, color, edge, p=(0, 0, 0), r=(0, 0, 0), n=22, bevel=.032, top=None, flat=.0, seed=None, cls='rock'):
        """Chunky bevelled boulder: convex hull with light worn edges."""
        rnd = random.Random(seed if seed is not None else random.random())
        b = bmesh.new()
        for i in range(n):
            z = 1 - 2 * (i + .5) / n
            a = i * 2.399963 + rnd.uniform(-.35, .35)
            q = math.sqrt(1 - z * z)
            v = Vector((q * math.cos(a), q * math.sin(a), z)) * rnd.uniform(.86, 1.06)
            v.z = max(-.72, min(v.z, 1 - flat))
            b.verts.new((v.x * size[0], v.y * size[1], v.z * size[2]))
        res = bmesh.ops.convex_hull(b, input=b.verts[:])
        bmesh.ops.delete(b, geom=[g for g in b.verts if not g.link_faces], context='VERTS')
        bmesh.ops.dissolve_limit(b, angle_limit=math.radians(21), verts=b.verts[:], edges=b.edges[:])
        bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel * min(size) * 2, segments=2, profile=.5, affect='EDGES', material=1, clamp_overlap=True)
        bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
        b.normal_update()
        c, e = srgb(color), srgb(edge)
        t = srgb(top) if top else mix(c, e, .5)
        idx = {}
        zmin, zmax = -.72 * size[2], size[2]

        def fn(co, nn):
            up = max(0, nn.z)
            base = mix(c, t, max(0, min(1, (up - .55) * 3)))
            g = .74 + .3 * (co.z - zmin) / (zmax - zmin)
            return tuple(x * g for x in base)
        # bevel faces get the worn edge colour: split into two adds
        low = b.copy()
        for f in [f for f in low.faces if f.material_index != 1]:
            low.faces.remove(f)
        for f in [f for f in b.faces if f.material_index == 1]:
            b.faces.remove(f)
        m = xf(p, r)
        self.add(b, cls, fn, m)
        self.add(low, cls, lambda co, nn: mix(fn(co, nn), e, .24 if nn.z > -.2 else .06), m)
        return self

    def raw(self, verts, faces, colors, cls='fur', m=Matrix()):
        dst = self.bm(cls)
        col = dst.loops.layers.float_color['Col']
        vs = [dst.verts.new(m @ Vector(v)) for v in verts]
        for f in faces:
            try:
                nf = dst.faces.new([vs[i] for i in f])
            except ValueError:
                continue
            nf.smooth = True
            for l, i in zip(nf.loops, f):
                l[col] = (*colors[i], 1)
        return self

    def leaves(self, center, radius, count, size, colors, squash=(1, 1, 1), droop=.2, curl=.35, seed=1, low=-.35):
        """Leaf cards laid over a ball; normals come from the ball so it shades softly."""
        rnd = random.Random(seed)
        dst = self.bm('leaf')
        col = dst.loops.layers.float_color['Col']
        c = Vector(center)
        if not hasattr(self, 'soft'):
            self.soft = []
        for i in range(count):
            z = 1 - 2 * (i + .5) / count
            if z < low:
                continue
            a = i * 2.399963
            q = math.sqrt(1 - z * z)
            n = Vector((q * math.cos(a), q * math.sin(a), z))
            pos = c + Vector((n.x * squash[0], n.y * squash[1], n.z * squash[2])) * radius * rnd.uniform(.86, 1.04)
            out = (n + Vector((0, 0, -droop - .5 * (1 - z)))).normalized()
            side = out.cross(n)
            side = side.normalized() if side.length > .01 else Vector((1, 0, 0))
            tang = (out - n * out.dot(n)).normalized() if (out - n * out.dot(n)).length > .01 else side.cross(n)
            s = size * rnd.uniform(.75, 1.25)
            kc = tint(rnd.choice(colors), (.72 + .42 * (z * .5 + .5)) * rnd.uniform(.9, 1.1))
            pts = [pos - tang * s * .5, pos + side * s * .36 + n * s * .12, pos + tang * s * .7 - n * s * curl * .5 + n * s * .15, pos - side * s * .36 + n * s * .12]
            f = dst.faces.new([dst.verts.new(x) for x in pts])
            f.smooth = True
            for j, l in enumerate(f.loops):
                l[col] = (*tint(kc, [.7, 1, 1.25, 1][j]), 1)
            self.soft.append((c.copy(), radius))
        return self

    def card(self, pts, uv, normals, colors):
        """A textured leaf quad. pts go around, uv is (u0, v0, u1, v1), normals and colours per corner."""
        if not hasattr(self, 'cards'): self.cards = []
        self.cards.append((pts, uv, normals, colors))
        return self

    # ---- output -----------------------------------------------------------
    def build(self, ao=True, ground=False, dist=1.2, strength=.85, parent=None, loc=(0, 0, 0), samples=20, weighted=True):
        """Create objects, bake occlusion into Col, return an empty holding them."""
        root = bpy.data.objects.new(self.name, None)
        bpy.context.scene.collection.objects.link(root)
        objs = []
        for cls, b in self.bms.items():
            me = bpy.data.meshes.new(f'{self.name}_{cls}')
            bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=1e-5) if cls not in ('leaf',) else None
            b.to_mesh(me)
            b.free()
            ob = bpy.data.objects.new(f'{self.name}__{cls}', me)
            bpy.context.scene.collection.objects.link(ob)
            m = bpy.data.materials.get(cls) or make_mat(cls)
            me.materials.clear(); me.materials.append(m)
            for poly in me.polygons:
                poly.material_index = 0
            if cls == 'leaf' and hasattr(self, 'soft'):
                pass
            elif weighted and cls not in ('fur', 'cloth', 'card', 'rock'):
                bpy.context.view_layer.objects.active = ob
                w = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
                w.weight = 60; w.keep_sharp = False
                bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
                bpy.ops.object.modifier_apply(modifier='wn')
            objs.append(ob)
        if ao and objs:
            bake_ao(objs, ground, dist, strength, samples)
        if hasattr(self, 'cards'):
            n = len(self.cards); me = bpy.data.meshes.new(self.name + '_card')
            me.from_pydata([tuple(p) for c in self.cards for p in c[0]], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(n)])
            uvl = me.uv_layers.new(name='UVMap'); ca = me.attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
            uvl.data.foreach_set('uv', np.array([[c[1][0], c[1][1], c[1][2], c[1][1], c[1][2], c[1][3], c[1][0], c[1][3]] for c in self.cards], 'f').ravel())
            ca.data.foreach_set('color', np.array([[*srgb(q), 1] for c in self.cards for q in c[3]], 'f').ravel())
            for f in me.polygons: f.use_smooth = True
            me.normals_split_custom_set([tuple(Vector(q).normalized()) for c in self.cards for q in c[2]])
            ob = bpy.data.objects.new(f'{self.name}__card', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(card_mat()); objs.append(ob)
        for o in objs:
            ca = o.data.color_attributes
            ca.active_color = ca['Col']; ca.render_color_index = ca.find('Col')
            o.parent = root
        root.location = loc
        if parent:
            root.parent = parent
        return root


def card_mat():
    m = bpy.data.materials.get('cardmat')
    if m: return m
    import os
    m = bpy.data.materials.new('cardmat'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = .7
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../visual/textures/foliage.webp')); vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1
    nt.links.new(t.outputs['Color'], x.inputs[6]); nt.links.new(vc.outputs['Color'], x.inputs[7]); nt.links.new(x.outputs[2], bs.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], bs.inputs['Alpha'])
    return m


def make_mat(cls):
    m = bpy.data.materials.new(cls)
    m.use_nodes = True
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    rough, metal = CLASSES[cls]
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
    return m


def bake_ao(objs, ground, dist, strength, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.light_settings.distance = dist
    hidden = [o for o in sc.objects if o not in objs and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    pl = None
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.01))
        pl = bpy.context.object
    for o in objs:
        a = o.data.attributes.new('AO', 'BYTE_COLOR', 'CORNER')
        o.data.color_attributes.active_color = o.data.color_attributes['AO']
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        n = len(o.data.loops)
        A, C = np.empty(n * 4, 'f'), np.empty(n * 4, 'f')
        o.data.attributes['AO'].data.foreach_get('color', A)
        o.data.attributes['Col'].data.foreach_get('color', C)
        A, C = A.reshape(-1, 4), C.reshape(-1, 4)
        # average per vertex so shared corners never flicker
        vi = np.empty(n, 'i'); o.data.loops.foreach_get('vertex_index', vi)
        k = np.bincount(vi, A[:, 0]) / np.maximum(1, np.bincount(vi))
        occ = 1 - strength * (1 - k[vi]) ** 1.15
        warm = np.array([1, .93, .97])  # occlusion leans a little violet, never grey
        C[:, :3] *= occ[:, None] ** np.array([1, 1.08, .96])
        o.data.attributes['Col'].data.foreach_set('color', C.ravel())
        o.data.attributes.remove(o.data.attributes['AO'])
        o.data.color_attributes.active_color = o.data.color_attributes['Col']
    if pl:
        bpy.data.objects.remove(pl)
    for o in hidden:
        o.hide_render = False


# ---- blended organic shapes ------------------------------------------------
def organic(prims, res=.03, pad=.15, tris=None, smooth=2):
    """Smooth union of ellipsoids and capsules, meshed with marching cubes.
    prims: ('s', centre, radii, colour[, blend]) or ('c', a, b, ra, rb, colour[, blend])
    Returns verts, faces, colours. Colours are sharpened so markings stay crisp."""
    from skimage.measure import marching_cubes
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for q in prims:
        if q[0] == 's':
            c, rr = np.array(q[1], 'f'), np.array(q[2] if hasattr(q[2], '__len__') else [q[2]] * 3, 'f')
            lo, hi = np.minimum(lo, c - rr), np.maximum(hi, c + rr)
        else:
            a, b, m = np.array(q[1], 'f'), np.array(q[2], 'f'), max(q[3], q[4])
            lo, hi = np.minimum(lo, np.minimum(a, b) - m), np.maximum(hi, np.maximum(a, b) + m)
    lo -= pad; hi += pad
    dims = np.ceil((hi - lo) / res).astype(int) + 1

    def dist(q, P):
        if q[0] == 's':
            c, rr = np.array(q[1], 'f'), np.array(q[2] if hasattr(q[2], '__len__') else [q[2]] * 3, 'f')
            d = (P - c) / rr
            k0 = np.linalg.norm(d, axis=-1)
            k1 = np.linalg.norm(d / rr, axis=-1) + 1e-6
            return k0 * (k0 - 1) / k1
        a, b, ra, rb = np.array(q[1], 'f'), np.array(q[2], 'f'), q[3], q[4]
        ab = b - a
        t = np.clip(((P - a) @ ab) / (ab @ ab + 1e-9), 0, 1)
        return np.linalg.norm(P - (a + t[..., None] * ab), axis=-1) - (ra + (rb - ra) * t)

    g = np.stack(np.meshgrid(*[lo[i] + np.arange(dims[i]) * res for i in range(3)], indexing='ij'), -1).astype('f')
    F = None
    for q in prims:
        d = dist(q, g)
        k = q[4] if q[0] == 's' and len(q) > 4 else q[6] if q[0] == 'c' and len(q) > 6 else .06
        if F is None:
            F = d
        else:
            h = np.clip(.5 + .5 * (F - d) / k, 0, 1)
            F = F * (1 - h) + d * h - k * h * (1 - h)
    V, T, _, _ = marching_cubes(F, 0, spacing=(res,) * 3)
    V = V + lo
    me = bpy.data.meshes.new('o'); me.from_pydata(V.tolist(), [], T.tolist())
    ob = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    if smooth:
        s = ob.modifiers.new('s', 'SMOOTH'); s.iterations = smooth; s.factor = .5
    if tris and len(T) > tris:
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = tris / len(T)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
    V = np.array([v.co[:] for v in m2.vertices]); faces = [list(p.vertices) for p in m2.polygons]
    ev.to_mesh_clear(); bpy.data.objects.remove(ob)
    D = np.stack([dist(q, V) for q in prims], -1)
    W = np.exp(-(D - D.min(-1, keepdims=True)) / .012)
    cols = np.array([srgb(q[3] if q[0] == 's' else q[5]) for q in prims])
    C = (W @ cols) / W.sum(-1, keepdims=True)
    # marching cubes winding check
    f0 = np.array([V[f] for f in faces[:4000]]) if len({len(f) for f in faces}) == 1 else None
    if f0 is not None:
        nn = np.cross(f0[:, 1] - f0[:, 0], f0[:, 2] - f0[:, 0]); cc = f0.mean(1)
        if ((cc @ np.zeros(3)) * 0 + np.einsum('ij,ij->i', cc, nn)).sum() * 1.0 < np.einsum('ij,j->i', nn, V.mean(0)).sum():
            faces = [f[::-1] for f in faces]
    return V.tolist(), faces, C.tolist()


def export(path, roots):
    bpy.ops.object.select_all(action='DESELECT')

    def sel(o):
        o.select_set(True)
        for c in o.children:
            sel(c)
    for r in roots:
        sel(r)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_normals=True, export_texcoords=True, export_animations=False, export_extras=False)


def preview(path, target=(0, 0, 1.5), cam=(8, -14, 5), size=(960, 540), lens=45, samples=24, bg='#9fd0ee'):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    if sc.world is None:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    b = sc.world.node_tree.nodes.get('Background')
    if b:
        b.inputs[0].default_value = (*srgb(bg), 1); b.inputs[1].default_value = .8
    made = []
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.object; made.append(g)
    gm = bpy.data.materials.new('g'); gm.use_nodes = True
    gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb('#e0a868'), 1); g.data.materials.append(gm)
    L = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); L.data.energy = 4; L.data.angle = .05; L.data.color = (1, .92, .8)
    L.rotation_euler = (math.radians(42), math.radians(22), 0); sc.collection.objects.link(L); made.append(L)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); c.data.lens = lens; c.location = cam
    c.rotation_euler = (Vector(target) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(c); made.append(c); sc.camera = c
    sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in made:
        bpy.data.objects.remove(o)


# ---- compact export ---------------------------------------------------------
def pack(path, roots):
    """Writes ready-to-draw arrays: header JSON + int16 positions, int8 normals,
    square-root encoded RGBA, optional uv, 32 bit indices. Y up."""
    import json, struct
    if os.environ.get('KIT'):  # keep the full scene for the still pictures
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['KIT'] + '/' + os.path.basename(path).replace('.bin', '.blend'))
        if os.environ.get('KIT_ONLY'): return
    head, blobs, off = {}, [], 0

    def push(a):
        nonlocal off
        b = a.tobytes(); b += b'\0' * (-len(b) % 4); o = off; blobs.append(b); off += len(b); return o
    for r in roots:
        parts = []
        groups = {}
        for ob in r.children:
            me = ob.data; me.calc_loop_triangles(); cls = ob.name.split('__')[1].split('.')[0]
            nl = len(me.loops); g = lambda c, k, n, t='f': (lambda x: (c.foreach_get(k, x), x)[1])(np.empty(n, t))
            vi = g(me.loops, 'vertex_index', nl, 'i'); P = g(me.vertices, 'co', len(me.vertices) * 3).reshape(-1, 3)[vi]
            N = g(me.corner_normals, 'vector', nl * 3).reshape(-1, 3); C = g(me.attributes['Col'].data, 'color', nl * 4).reshape(-1, 4)
            uv = g(me.uv_layers[0].data, 'uv', nl * 2).reshape(-1, 2) if cls in ('wood', 'card') and me.uv_layers else np.zeros((nl, 2), 'f')
            P = P[:, [0, 2, 1]] * [1, 1, -1]; N = N[:, [0, 2, 1]] * [1, 1, -1]
            if cls not in ('fur',): C[:, 3] = 1
            # everything solid shares one material; roughness, metal, wood grain and glow travel per vertex
            hard = cls in ('paint', 'metal', 'iron', 'wood', 'matte', 'cloth', 'eye', 'glow'); ro, mt = {'eye': (.10, 0), 'paint': (.30, 0), 'glow': (.6, 0)}.get(cls, CLASSES.get(cls, (.8, 0)))
            M4 = np.tile([round(ro * 255), round(mt * 255), 255 * (cls == 'wood'), 255 * (cls == 'glow')], (nl, 1)); tl = g(me.loop_triangles, 'loops', len(me.loop_triangles) * 3, 'i')
            k = 'solid' if hard else cls; e = groups.setdefault(k, []); base = sum(len(x[0]) for x in e); e.append((P, N, C, uv, M4, tl + base))
        for cls, e in groups.items():
            P, N, C, UV, M4, tl = [np.concatenate([x[i] for x in e]) for i in range(6)]
            lo, hi = P.min(0), P.max(0); sz = np.maximum(hi - lo, 1e-5)
            rows = np.concatenate([np.round((P - lo) / sz * 65535).astype('i4'), np.round(N * 127).astype('i4'), np.round(np.sqrt(np.clip(C, 0, 1)) * 255).astype('i4'), np.round(UV * 2048).astype('i4'), M4.astype('i4')], 1)
            q, inv = np.unique(rows, axis=0, return_inverse=True); t = inv.reshape(-1)[tl].reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
            u, fi = np.unique(t.reshape(-1), return_index=True); keep = u[np.argsort(fi)]; order = np.zeros(len(q), 'i8'); order[keep] = np.arange(len(keep)); q = q[keep]; t = order[t]; w = 2 if len(q) < 65536 else 4; z1 = np.zeros((len(q), 1), 'i4')
            d = dict(cls=cls, n=len(q), i=int(t.size), w=w, lo=[round(float(x), 5) for x in lo], sz=[round(float(x), 5) for x in sz], p=push(np.concatenate([q[:, :3], z1], 1).astype('u2')), nn=push(np.concatenate([q[:, 3:6], z1], 1).astype('i1')), c=push(q[:, 6:10].astype('u1')))
            if cls == 'solid': d['m'] = push(q[:, 12:16].astype('u1'))
            if cls in ('solid', 'card'): d['uv'] = push(np.clip(q[:, 10:12], -32767, 32767).astype('i2'))
            d['ix'] = push(t.reshape(-1).astype('u2' if w == 2 else 'u4')); parts.append(d)
        head[r.name] = parts
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    os_ = __import__('os'); os_.makedirs(os_.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(struct.pack('<4sI', b'LOCO', len(h)) + h + b''.join(blobs)); print('packed', path.split('/')[-1], round(off / 1e6, 2), 'MB')
